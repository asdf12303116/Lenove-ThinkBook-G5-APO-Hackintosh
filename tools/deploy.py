#!/usr/bin/env python3
"""NullArc system-side staging and deployment manager.

The repository produces build outputs; this tool stages a ready-to-deploy tree
under ``~/gpu/payload`` (and installs the latest nullarc tools under
``~/gpu/tools/nullarc``), then checks/applies/rolls back the system-side
NullArc components. ESP/EFI files are intentionally outside this tool.
"""

from __future__ import annotations

import argparse
import ctypes
import fcntl
import hashlib
import json
import os
import plistlib
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_GPU = Path(os.environ.get("NULLARC_GPU_ROOT", "~/gpu")).expanduser()
DEFAULT_REPO = Path(os.environ.get("NULLARC_REPO", "~/project/Lenove-ThinkBook-G5-APO-Hackintosh")).expanduser()
ALL_COMPONENTS = ("runtime", "startup", "config", "phxaccel", "nvmtl")

LIVE_REL = {
    "app": Path("Library/Application Support/Nullarc"),
    "shared": Path("Users/Shared/phx-v2"),
    "extensions": Path("Library/Extensions"),
    "auxkc": Path("Library/KernelCollections/AuxiliaryKernelExtensions.kc"),
    "daemons": Path("Library/LaunchDaemons"),
    "prefs": Path("Library/Preferences"),
    "gpubundles": Path("Library/GPUBundles"),
    "phxaccel": Path("Library/Extensions/PhxAccel.kext"),
    "nvmtl": Path("Library/GPUBundles/NVMTLDriver.bundle"),
    "nmtrust_kext": Path("Library/Extensions/NMTrustList.kext"),
    "vcn_plugin": Path("Library/GPUBundles/nvmtl/PhxVcnVideoDecoder.bundle/Contents/MacOS/PhxVcnVideoDecoder"),
}
LIVE_BOOT_BRINGUP_REL = LIVE_REL["shared"] / "gpu" / "phxctl" / "phx_boot_bringup"
NON_DEPLOY_FIRMWARE = frozenset({"copyright.txt"})
TOOL_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def macho_without_uuid(data: bytes) -> bytes | None:
    if len(data) < 32:
        return None
    magic = struct.unpack_from("<I", data, 0)[0]
    if magic == 0xFEEDFACF:
        header_size = 32
    elif magic == 0xFEEDFACE:
        header_size = 28
    else:
        return None
    ncmds = struct.unpack_from("<I", data, 16)[0]
    out = bytearray(data)
    off = header_size
    for _ in range(ncmds):
        if off + 8 > len(out):
            return None
        cmd, cmdsize = struct.unpack_from("<II", out, off)
        if cmdsize < 8 or off + cmdsize > len(out):
            return None
        if cmd == 0x1B and cmdsize >= 24:  # LC_UUID
            out[off + 8:off + 24] = b"\0" * 16
        off += cmdsize
    return bytes(out)


def normalized_sha256(path: Path) -> str:
    data = path.read_bytes()
    filtered = macho_without_uuid(data)
    return sha256_bytes(filtered if filtered is not None else data)


def expected_entry_digest(entry: dict) -> str:
    return entry["normalized_sha256"] if entry.get("normalize_uuid") else entry["sha256"]


def entry_sha(path: Path, entry: dict) -> str:
    return normalized_sha256(path) if entry.get("normalize_uuid") else sha256_file(path)


def run(cmd: list[str], *, check: bool = True, input_data: bytes | None = None,
        timeout: int = 180) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, env=TOOL_ENV, input=input_data,
                          timeout=timeout)
    if check and proc.returncode:
        raise RuntimeError(
            f"{cmd[0]} failed ({proc.returncode}): "
            f"{proc.stderr.decode('utf-8', 'replace')[-1800:]} "
            f"{proc.stdout.decode('utf-8', 'replace')[-600:]}"
        )
    return proc


def root_path(live_root: Path, rel: str | Path) -> Path:
    return live_root / rel


def require_root(live_root: Path) -> None:
    if live_root.resolve() == Path("/").resolve() and os.geteuid() != 0:
        raise SystemExit("This operation requires root (use sudo).")


def code_sign_cdhash(path: Path) -> str:
    proc = run(["/usr/bin/codesign", "-dv", "--verbose=4", str(path)], check=False)
    text = (proc.stderr or proc.stdout).decode("utf-8", "replace")
    for line in text.splitlines():
        if line.startswith("CDHash="):
            return line.split("=", 1)[1].strip()
    return ""


def trust_list_hashes(trust_bundle: Path) -> set[str]:
    plist = trust_bundle / "Contents/Info.plist"
    data = plistlib.loads(plist.read_bytes())
    raw = (data.get("IOKitPersonalities", {}).get("NMTrustList", {})
           .get("NMTrustCDHashes", []))
    return {x.hex() for x in raw if isinstance(x, bytes)}


def load_manifest(gpu: Path) -> dict:
    path = gpu / "payload" / "manifest.json"
    if not path.is_file():
        raise SystemExit(f"缺少 payload 清单: {path}；请先运行 tools/deploy.py stage")
    return json.loads(path.read_text())


def save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def copy_file(src: Path, dst: Path, mode: int = 0o644) -> None:
    if not src.is_file():
        raise SystemExit(f"缺少构建文件: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    dst.chmod(mode)


def tree_hashes(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): sha256_file(p)
            for p in sorted(root.rglob("*")) if p.is_file()}


def detect_repo(args: argparse.Namespace) -> Path:
    candidates = [Path(args.repo_root).expanduser()] if getattr(args, "repo_root", None) else []
    candidates += [Path.cwd(), Path(__file__).resolve().parent.parent, DEFAULT_REPO]
    for candidate in candidates:
        if (candidate / "versions.lock.json").is_file() and (candidate / "tools" / "build_kexts.py").is_file():
            return candidate.resolve()
    raise SystemExit("找不到项目根目录；请使用 --repo-root 指定当前仓库")


def install_latest_nullarc_tools(repo: Path, gpu: Path) -> None:
    sub = repo / "src" / "kexts" / "nullarc"
    required = [
        sub / "tools" / "nullarc-ctl",
        sub / "tools" / "nullarc_ctl" / "common.py",
        sub / "tools" / "security" / "gen-cdhash-manifest.py",
        sub / "src" / "nmtrust" / "NMTrustList-Info.plist.in",
    ]
    for path in required:
        if not path.is_file():
            raise SystemExit(f"nullarc 子模块缺少 {path.relative_to(repo)}；请运行 git submodule update --init --recursive")
    target = gpu / "tools" / "nullarc"
    if target.exists():
        shutil.rmtree(target)
    (target / "tools").mkdir(parents=True)
    (target / "src").mkdir(parents=True)
    shutil.copy2(sub / "tools" / "nullarc-ctl", target / "tools" / "nullarc-ctl")
    (target / "tools" / "nullarc-ctl").chmod(0o755)
    shutil.copytree(sub / "tools" / "nullarc_ctl", target / "tools" / "nullarc_ctl",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(sub / "tools" / "security", target / "tools" / "security",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(sub / "src" / "nmtrust", target / "src" / "nmtrust",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if (target / "tools" / "security" / "gen-cdhash-manifest.py").is_file():
        (target / "tools" / "security" / "gen-cdhash-manifest.py").chmod(0o755)
    version = run([sys.executable, "-B", str(target / "tools" / "nullarc-ctl"), "--version"]).stdout.decode().strip()
    print(f"[ok] latest nullarc-ctl installed: {version}")


def stage(args: argparse.Namespace) -> int:
    repo = detect_repo(args)
    gpu = args.gpu_root
    build = repo / "build"
    required = [
        build / "kexts" / "PhxAccel.kext",
        build / "nvmtl" / "NVMTLDriver.bundle",
        build / "nvmtl" / "manifest.json",
        build / "bin" / "phx-vcnstage",
        build / "bin" / "phx_boot_bringup",
        build / "runtime" / "Nullarc" / "nullarc-boot-orchestrator.sh",
        build / "runtime" / "startup" / "phx_v2_startup.py",
        build / "firmware" / "vcn_4_0_2.bin",
    ]
    for path in required:
        if not path.exists():
            raise SystemExit(f"缺少 {path}；请先运行完整构建（含 --with-nvmtl）")

    payload = gpu / "payload"
    if payload.exists():
        shutil.rmtree(payload)
    payload.mkdir(parents=True)
    manifest: dict = {
        "schema": "nullarc-payload/1",
        "created_utc": utc_now(),
        "components": {},
    }
    try:
        manifest["repo_commit"] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    except subprocess.CalledProcessError:
        manifest["repo_commit"] = ""
    try:
        manifest["submodule_commit"] = subprocess.check_output(
            ["git", "-C", str(repo / "src" / "kexts" / "nullarc"), "rev-parse", "HEAD"], text=True).strip()
    except subprocess.CalledProcessError:
        manifest["submodule_commit"] = ""

    def add_files(component: str, mapping: list[tuple[Path, str, str, int | bool]]) -> None:
        comp = manifest["components"].setdefault(
            component, {"name": component, "kind": "files", "entries": []})
        for src, rel_dest, target_rel, settings in mapping:
            if isinstance(settings, tuple):
                mode, normalize_uuid = settings
            else:
                mode, normalize_uuid = 0o644, bool(settings)
            dst = payload / rel_dest
            copy_file(src, dst, mode)
            entry = {
                "path": rel_dest,
                "target": target_rel,
                "mode": mode,
                "normalize_uuid": normalize_uuid,
                "sha256": sha256_file(dst),
            }
            if normalize_uuid:
                entry["normalized_sha256"] = normalized_sha256(dst)
            comp["entries"].append(entry)

    # phxaccel bundle
    def add_bundle(component: str, src: Path, rel_dir: str, target_rel: str,
                   executable: str) -> None:
        dst = payload / rel_dir
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, symlinks=True)
        run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(dst)])
        exe = dst / executable
        if not exe.is_file():
            raise SystemExit(f"bundle 缺少 executable: {exe}")
        manifest["components"][component] = {
            "name": component,
            "kind": "bundle",
            "path": rel_dir,
            "target": target_rel,
            "executable": executable,
            "executable_sha256": sha256_file(exe),
            "normalized_executable_sha256": normalized_sha256(exe),
            "executable_uuid": uuid_of(exe),
            "executable_cdhash": code_sign_cdhash(dst),
            "files": tree_hashes(dst),
        }

    add_bundle("phxaccel", build / "kexts" / "PhxAccel.kext",
               "phxaccel/PhxAccel.kext", str(LIVE_REL["phxaccel"]), "Contents/MacOS/PhxAccel")
    add_bundle("nvmtl", build / "nvmtl" / "NVMTLDriver.bundle",
               "nvmtl/NVMTLDriver.bundle", str(LIVE_REL["nvmtl"]), "Contents/MacOS/NVMTLDriver")
    shutil.copy2(build / "nvmtl" / "manifest.json", payload / "nvmtl" / "manifest.json")
    manifest["components"]["nvmtl"]["build_manifest"] = "nvmtl/manifest.json"

    # runtime
    runtime_mapping = []
    for src in sorted((build / "runtime" / "Nullarc").iterdir()):
        if src.is_file():
            runtime_mapping.append((src, f"runtime/{src.name}",
                                    str(LIVE_REL["app"] / src.name), (0o755, False)))
    runtime_mapping.append((build / "bin" / "phx-vcnstage", "runtime/phx-vcnstage",
                            str(LIVE_REL["app"] / "phx-vcnstage"), (0o755, True)))
    runtime_mapping.append((build / "firmware" / "vcn_4_0_2.bin", "runtime/vcn_4_0_2.bin",
                            str(LIVE_REL["app"] / "vcn_4_0_2.bin"), (0o644, False)))
    add_files("runtime", runtime_mapping)

    # startup
    startup_mapping = []
    for name in ("phx_v2_startup.py", "startup-config.m2.json",
                 "startup-config.trial.json", "pm-gate.conf"):
        mode = 0o755 if name.endswith(".py") else 0o644
        startup_mapping.append((build / "runtime" / "startup" / name,
                                f"startup/startup/{name}",
                                str(LIVE_REL["shared"] / "startup" / name), (mode, False)))
    startup_mapping.append((build / "bin" / "phx_boot_bringup", "startup/phx_boot_bringup",
                            str(LIVE_BOOT_BRINGUP_REL), (0o755, False)))
    for src in sorted((build / "firmware").iterdir()):
        if src.is_file() and src.name not in NON_DEPLOY_FIRMWARE:
            startup_mapping.append((src, f"startup/fw/{src.name}",
                                    str(LIVE_REL["shared"] / "gpu" / "fw" / src.name),
                                    (0o644, False)))
    add_files("startup", startup_mapping)

    # config
    config_mapping = []
    for src in sorted((repo / "src" / "deploy" / "launchd").glob("*.plist")):
        config_mapping.append((src, f"config/launchd/{src.name}",
                               str(LIVE_REL["daemons"] / src.name), (0o644, False)))
    for src in sorted((repo / "src" / "deploy" / "preferences").iterdir()):
        if src.is_file():
            config_mapping.append((src, f"config/preferences/{src.name}",
                                   str(LIVE_REL["prefs"] / src.name), (0o644, False)))
    for src in sorted((repo / "src" / "deploy" / "gpubundles").iterdir()):
        if src.is_file():
            config_mapping.append((src, f"config/gpubundles/{src.name}",
                                   str(LIVE_REL["gpubundles"] / src.name), (0o644, False)))
    add_files("config", config_mapping)

    save_json(payload / "manifest.json", manifest)
    save_json(gpu / "state" / "staged.json", {
        "schema": "nullarc-stage-state/1",
        "staged_utc": manifest["created_utc"],
        "repo_commit": manifest.get("repo_commit", ""),
        "submodule_commit": manifest.get("submodule_commit", ""),
        "payload_manifest_sha256": sha256_file(payload / "manifest.json"),
    })

    deploy_dir = gpu / "deploy"
    deploy_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__).resolve(), deploy_dir / "deploy.py")
    (deploy_dir / "deploy.py").chmod(0o755)
    install_latest_nullarc_tools(repo, gpu)
    for sub in ("backups", "logs", "state"):
        (gpu / sub).mkdir(parents=True, exist_ok=True)
    readme = repo / "src" / "deploy" / "GPU-README.md"
    if readme.is_file():
        shutil.copy2(readme, gpu / "README.md")
    counts = {name: (len(comp.get("entries", [])) if comp["kind"] == "files"
                     else len(comp.get("files", {})))
              for name, comp in manifest["components"].items()}
    print(f"Staged payload at {payload}")
    for name in ALL_COMPONENTS:
        print(f"  {name:9} {counts.get(name, 0)} files")
    print(f"Deployed tool copy: {gpu / 'deploy' / 'deploy.py'}")
    return 0


def compare_entry(live_root: Path, entry: dict) -> tuple[str, str]:
    expected = expected_entry_digest(entry)
    target = root_path(live_root, entry["target"])
    try:
        target.stat()
    except FileNotFoundError:
        return "MISSING", "-"
    except PermissionError:
        return "UNKNOWN", "need-root"
    try:
        actual = entry_sha(target, entry)
    except PermissionError:
        return "UNKNOWN", "need-root"
    if actual == expected:
        return "OK", actual[:12]
    return "DIFF", f"{actual[:12]} != {expected[:12]}"


def bundle_files_status(live_root: Path, comp: dict) -> tuple[str, str]:
    expected_files = comp.get("files", {})
    executable = comp["executable"]
    root = root_path(live_root, comp["target"])
    others = [rel for rel in sorted(expected_files) if rel != executable]
    missing: list[str] = []
    changed: list[str] = []
    unreadable = False
    for rel in others:
        path = root / rel
        try:
            path.stat()
        except FileNotFoundError:
            missing.append(rel)
            continue
        except PermissionError:
            unreadable = True
            continue
        try:
            actual = sha256_file(path)
        except PermissionError:
            unreadable = True
            continue
        if actual != expected_files[rel]:
            changed.append(rel)
    if missing or changed:
        parts: list[str] = []
        if missing:
            parts.append("missing=" + ",".join(missing))
        if changed:
            parts.append("changed=" + ",".join(changed))
        if unreadable:
            parts.append("unreadable=some")
        return "DIFF", " ".join(parts)
    if unreadable:
        return "UNKNOWN", "need-root"
    return "OK", f"{len(others)} files"


def auxkc_status(live_root: Path, comp: dict) -> tuple[str, str]:
    aux = root_path(live_root, str(LIVE_REL["auxkc"]))
    live_bundle = root_path(live_root, comp["target"])
    live_exe = live_bundle / comp["executable"]
    if not live_exe.is_file():
        return "MISSING", "PhxAccel executable"
    try:
        rows = kmutil_inventory(aux)
    except Exception as exc:
        return "UNKNOWN", (str(exc).splitlines() or [repr(exc)])[0][:90]
    wanted = (comp.get("executable_uuid") or uuid_of(live_exe)).upper()
    entry = rows.get("com.luuumi.PhxAccel")
    if entry is None:
        return "DIFF", "AuxKC missing PhxAccel"
    _, bundle_path, actual_uuid = entry
    if Path(bundle_path) != live_bundle:
        return "DIFF", f"path {bundle_path}"
    if actual_uuid.upper() != wanted:
        return "DIFF", f"uuid {actual_uuid[:8]} != {wanted[:8]}"
    return "OK", f"{actual_uuid[:8]} {live_bundle.name}"


def nvmtl_trust_status(live_root: Path, comp: dict) -> tuple[str, str]:
    trust_bundle = root_path(live_root, str(LIVE_REL["nmtrust_kext"]))
    plugin = root_path(live_root, str(LIVE_REL["vcn_plugin"]))
    try:
        hashes = trust_list_hashes(trust_bundle)
    except FileNotFoundError:
        return "MISSING", "NMTrustList Info.plist"
    except PermissionError:
        return "UNKNOWN", "need-root"
    except Exception as exc:
        return "DIFF", (str(exc).splitlines() or [repr(exc)])[0][:90]
    wanted = comp.get("executable_cdhash") or ""
    if not wanted:
        return "UNKNOWN", "manifest missing CDHash"
    if wanted not in hashes:
        return "DIFF", f"NVMTL {wanted[:12]} missing"
    detail = f"NVMTL {wanted[:10]}"
    if plugin.is_file():
        try:
            plugin_cd = code_sign_cdhash(plugin)
        except Exception as exc:
            return "UNKNOWN", (str(exc).splitlines() or [repr(exc)])[0][:90]
        if not plugin_cd:
            return "DIFF", "VCN plugin CDHash unreadable"
        if plugin_cd not in hashes:
            return "DIFF", f"VCN {plugin_cd[:12]} missing"
        detail += f" + VCN {plugin_cd[:10]}"
    return "OK", f"{detail} ({len(hashes)} hashes)"


def compare_component(live_root: Path, gpu: Path, comp: dict) -> list[tuple[str, str]]:
    rows = []
    if comp["kind"] == "files":
        for entry in comp.get("entries", []):
            state, detail = compare_entry(live_root, entry)
            rows.append((str(entry["target"]), f"{state:7} {detail}"))
    else:
        target = root_path(live_root, comp["target"]) / comp["executable"]
        label = str(comp["target"])
        try:
            target.stat()
        except FileNotFoundError:
            rows.append((label, "MISSING"))
            return rows
        except PermissionError:
            rows.append((label, "UNKNOWN need-root"))
            return rows
        try:
            actual = sha256_file(target)
            actual_norm = normalized_sha256(target)
        except PermissionError:
            rows.append((label, "UNKNOWN need-root"))
            return rows
        if actual == comp["executable_sha256"]:
            rows.append((label, f"OK      {actual[:12]}"))
        elif actual_norm == comp["normalized_executable_sha256"]:
            rows.append((label, f"OK?     {actual[:12]} (UUID-only diff)"))
        else:
            rows.append((label, f"DIFF    {actual[:12]} != {comp['executable_sha256'][:12]}"))

        state, detail = bundle_files_status(live_root, comp)
        rows.append((f"{comp['target']} (files)", f"{state:7} {detail}"))
        name = comp.get("name", "")
        if name == "phxaccel":
            state, detail = auxkc_status(live_root, comp)
            rows.append((str(LIVE_REL["auxkc"]), f"{state:7} {detail} (PhxAccel)"))
        elif name == "nvmtl":
            state, detail = nvmtl_trust_status(live_root, comp)
            rows.append((str(LIVE_REL["nmtrust_kext"]), f"{state:7} {detail}"))
    return rows


def selected_components(names: list[str]) -> list[str]:
    if not names or names == ["all"]:
        return list(ALL_COMPONENTS)
    out = []
    for name in names:
        if name == "all":
            out.extend(ALL_COMPONENTS)
        elif name in ALL_COMPONENTS:
            out.append(name)
        else:
            raise SystemExit(f"未知组件: {name}; 可选: all, {', '.join(ALL_COMPONENTS)}")
    return list(dict.fromkeys(out))


def cmd_check(args: argparse.Namespace) -> int:
    manifest = load_manifest(args.gpu_root)
    comps = selected_components(args.components)
    drift = False
    for name in comps:
        comp = manifest["components"].get(name)
        if not comp:
            print(f"[{name}] manifest 缺少组件")
            drift = True
            continue
        print(f"[{name}]")
        for label, detail in compare_component(args.live_root, args.gpu_root, comp):
            print(f"  {detail:30} {label}")
            if not detail.startswith("OK"):
                drift = True
    return 1 if drift else 0


def cmd_status(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(args.gpu_root)
    except SystemExit as exc:
        print(exc)
        return 2
    print(f"gpu root: {args.gpu_root}")
    print(f"staged: {manifest.get('created_utc')} repo={manifest.get('repo_commit', '')[:12]} "
          f"submodule={manifest.get('submodule_commit', '')[:12]}")
    for name in ALL_COMPONENTS:
        comp = manifest["components"].get(name)
        if not comp:
            print(f"  {name:9} missing")
            continue
        rows = compare_component(args.live_root, args.gpu_root, comp)
        states = [d.split()[0] for _, d in rows]
        summary = "OK" if all(s.startswith("OK") for s in states) else ",".join(sorted(set(states)))
        print(f"  {name:9} {summary} ({len(rows)} targets)")
    tool = args.gpu_root / "tools" / "nullarc" / "tools" / "nullarc-ctl"
    if tool.is_file():
        ver = run([sys.executable, "-B", str(tool), "--version"]).stdout.decode().strip()
        print(f"  nullarc-ctl {ver} ({tool})")
    return 0


def atomic_write(target: Path, data: bytes, mode: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".nullarc-deploy-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    finally:
        Path(tmp_name).unlink(missing_ok=True)


def rename_swap(a: Path, b: Path) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renamex_np
    if rename(os.fsencode(a), os.fsencode(b), 2):  # RENAME_SWAP
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), f"{a} <-> {b}")


def backup_path(backup_dir: Path, source: Path, rel: str) -> str | None:
    if not source.exists():
        return None
    if source.is_dir():
        dst = backup_dir / "files" / rel
        shutil.copytree(source, dst, symlinks=True)
    else:
        dst = backup_dir / "files" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dst)
    return str(dst.relative_to(backup_dir))


def restore_backed_up(backup_dir: Path, target: Path, stored: str | None, mode: int | None = None) -> None:
    if stored is None:
        if target.is_file() or target.is_symlink():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
        return
    source = backup_dir / stored
    if source.is_dir():
        tmp = target.with_name(target.name + ".restore-tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(source, tmp, symlinks=True)
        if target.exists():
            shutil.rmtree(target)
        tmp.replace(target)
    else:
        data = source.read_bytes()
        atomic_write(target, data, mode if mode is not None else stat.S_IMODE(source.stat().st_mode))


def kmutil_inventory(path: Path) -> dict[str, tuple[str, str, str]]:
    out = run(["/usr/bin/kmutil", "inspect", "--no-header", "--show-kext-uuids", "-A", str(path)]).stdout.decode()
    rows = {}
    for line in out.splitlines():
        if "\t" not in line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        bid, version, bundle = parts[0], parts[1], parts[2]
        uuid = parts[3].strip().strip("()").upper() if len(parts) > 3 else ""
        rows[bid] = (version, bundle, uuid)
    return rows


def uuid_of(executable: Path) -> str:
    output = run(["/usr/bin/dwarfdump", "--uuid", str(executable)]).stdout.decode()
    m = re.search(r"UUID: ([0-9A-Fa-f-]{36}) ", output)
    if not m:
        raise RuntimeError(f"cannot read UUID: {executable}")
    return m.group(1).upper()


def build_auxkc(path: Path, rows: dict[str, tuple[str, str, str]]) -> None:
    cmd = ["/usr/bin/kmutil", "create", "--arch", "x86_64", "--new", "aux",
           "--boot-path", "/System/Library/KernelCollections/BootKernelExtensions.kc",
           "--system-path", "/System/Library/KernelCollections/SystemKernelExtensions.kc",
           "--allow-missing-kdk", "--kernel", "/System/Library/Kernels/kernel",
           "--repository", "/Library/Extensions", "--repository",
           "/Library/Apple/System/Library/Extensions", "-A", str(path)]
    for bid in sorted(rows):
        cmd.extend(["--bundle-path", rows[bid][1]])
    run(cmd)


def apply_phxaccel(live_root: Path, payload: Path, backup_dir: Path, comp: dict) -> list[dict]:
    live_bundle = root_path(live_root, comp["target"])
    live_exe = live_bundle / comp["executable"]
    payload_bundle = payload / comp["path"]
    if live_exe.is_file() and sha256_file(live_exe) == comp["executable_sha256"]:
        aux_state, aux_detail = auxkc_status(live_root, comp)
        if aux_state.startswith("OK"):
            print("  phxaccel: already current")
            return []
        print(f"  phxaccel: binary current, rebuilding AuxKC ({aux_state} {aux_detail})")
    aux = root_path(live_root, str(LIVE_REL["auxkc"]))
    actions = []
    bundle_backup = backup_path(backup_dir, live_bundle, "phxaccel/PhxAccel.kext")
    aux_backup = backup_path(backup_dir, aux, "phxaccel/AuxiliaryKernelExtensions.kc")
    actions.append({"type": "phxaccel", "bundle_target": comp["target"],
                    "aux_target": str(LIVE_REL["auxkc"]), "bundle_backup": bundle_backup,
                    "aux_backup": aux_backup})
    if live_root.resolve() != Path("/").resolve():
        raise RuntimeError("phxaccel apply 需要真实系统根目录")
    run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(payload_bundle)])
    base = kmutil_inventory(aux)
    accel_id = "com.luuumi.PhxAccel"
    if accel_id not in base:
        raise RuntimeError("live AuxKC 缺少 PhxAccel")
    expected_rows = dict(base)
    candidate_exe = payload_bundle / comp["executable"]
    expected_rows[accel_id] = (base[accel_id][0], str(live_bundle), uuid_of(candidate_exe))
    with tempfile.TemporaryDirectory(dir=live_bundle.parent, prefix=".phx-") as d, \
         tempfile.TemporaryDirectory(dir=aux.parent, prefix=".phx-") as k:
        staged_bundle = Path(d) / "PhxAccel.kext"
        new_aux = Path(k) / aux.name
        swapped_bundle = False
        swapped_aux = False
        try:
            shutil.copytree(payload_bundle, staged_bundle, symlinks=True)
            if live_bundle.exists():
                shutil.copytree(live_bundle, Path(d) / "old.kext", symlinks=True)
            else:
                raise RuntimeError(f"live bundle 不存在: {live_bundle}")
            rename_swap(staged_bundle, live_bundle)
            swapped_bundle = True
            run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(live_bundle)])
            build_auxkc(new_aux, base)
            if kmutil_inventory(new_aux) != expected_rows:
                raise RuntimeError("新建 AuxKC 与预期不符")
            rename_swap(new_aux, aux)
            swapped_aux = True
            if kmutil_inventory(aux) != expected_rows:
                raise RuntimeError("写入后的 AuxKC 与预期不符")
        except BaseException:
            try:
                if swapped_aux:
                    rename_swap(new_aux, aux)
                if swapped_bundle:
                    rename_swap(staged_bundle, live_bundle)
                elif aux_backup:
                    restore_backed_up(backup_dir, aux, aux_backup)
            finally:
                raise
    return actions


def sync_nvmtl_trust(tool: Path, live_root: Path) -> None:
    plugin = root_path(live_root, str(LIVE_REL["vcn_plugin"]))
    trust_cmd = [str(tool), "trust-sync", "--apply"]
    if plugin.is_file():
        trust_cmd += ["--extra-binary", str(plugin)]
    run(trust_cmd)


def apply_nvmtl(live_root: Path, gpu: Path, payload: Path, backup_dir: Path,
                comp: dict) -> list[dict]:
    live_bundle = root_path(live_root, comp["target"])
    live_exe = live_bundle / comp["executable"]
    bundle_current = False
    if live_exe.is_file():
        try:
            bundle_current = sha256_file(live_exe) == comp["executable_sha256"]
        except PermissionError:
            pass
    if live_root.resolve() != Path("/").resolve():
        raise RuntimeError("nvmtl apply 需要真实系统根目录")
    tool = gpu / "tools" / "nullarc" / "tools" / "nullarc-ctl"
    if not tool.is_file():
        raise RuntimeError(f"缺少最新版 nullarc-ctl: {tool}")
    payload_bundle = payload / comp["path"]
    run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(payload_bundle)])
    trust_bundle = root_path(live_root, str(LIVE_REL["nmtrust_kext"]))
    trust_backup = backup_path(backup_dir, trust_bundle, "nvmtl/NMTrustList.kext")
    aux_backup = backup_path(backup_dir, root_path(live_root, str(LIVE_REL["auxkc"])),
                             "nvmtl/AuxiliaryKernelExtensions.kc")

    if bundle_current:
        state, detail = nvmtl_trust_status(live_root, comp)
        if state.startswith("OK"):
            print("  nvmtl: already current")
            return []
        print(f"  nvmtl: binary current, repairing trust ({state} {detail})")
        actions = [{"type": "nvmtl", "swap_backup": None,
                    "trust_backup": trust_backup, "aux_backup": aux_backup,
                    "bundle_target": comp["target"]}]
        try:
            sync_nvmtl_trust(tool, live_root)
            state, detail = nvmtl_trust_status(live_root, comp)
            if not state.startswith("OK"):
                raise RuntimeError(f"NMTrustList 校验失败: {state} {detail}")
            if sha256_file(live_exe) != comp["executable_sha256"]:
                raise RuntimeError("NVMTLDriver live hash 与 payload 不符")
        except BaseException:
            try:
                if trust_backup:
                    restore_backed_up(backup_dir, trust_bundle, trust_backup)
                if aux_backup:
                    restore_backed_up(backup_dir, root_path(live_root, str(LIVE_REL["auxkc"])),
                                      aux_backup)
            finally:
                raise
        return actions

    swap_backup = backup_dir / "nvmtl-swap"
    actions = [{"type": "nvmtl", "swap_backup": str(swap_backup.relative_to(backup_dir)),
                "trust_backup": trust_backup, "aux_backup": aux_backup,
                "bundle_target": comp["target"]}]
    try:
        run([str(tool), "swap", "--bundle", str(payload_bundle),
             "--backup-dir", str(swap_backup), "--apply", "--allow-unlisted-cdhash"])
        sync_nvmtl_trust(tool, live_root)
        if sha256_file(live_exe) != comp["executable_sha256"]:
            raise RuntimeError("NVMTLDriver live hash 与 payload 不符")
        state, detail = nvmtl_trust_status(live_root, comp)
        if not state.startswith("OK"):
            raise RuntimeError(f"NMTrustList 校验失败: {state} {detail}")
    except BaseException:
        try:
            if (swap_backup / "swap-manifest.json").exists():
                run([str(tool), "rollback", "--backup-dir", str(swap_backup), "--apply"], check=False)
            if trust_backup:
                restore_backed_up(backup_dir, trust_bundle, trust_backup)
            if aux_backup:
                restore_backed_up(backup_dir, root_path(live_root, str(LIVE_REL["auxkc"])),
                                  aux_backup)
        finally:
            raise
    return actions


def rollback_actions(backup_dir: Path, live_root: Path, gpu: Path, actions: list[dict]) -> None:
    for action in reversed(actions):
        typ = action["type"]
        if typ == "file":
            restore_backed_up(backup_dir, root_path(live_root, action["target"]),
                              action.get("backup"), action.get("mode"))
        elif typ == "phxaccel":
            bundle = root_path(live_root, action["bundle_target"])
            if action.get("bundle_backup"):
                src = backup_dir / action["bundle_backup"]
                tmp = bundle.with_name(bundle.name + ".rollback-tmp")
                if tmp.exists():
                    shutil.rmtree(tmp)
                shutil.copytree(src, tmp, symlinks=True)
                if bundle.exists():
                    shutil.rmtree(bundle)
                tmp.replace(bundle)
            aux = root_path(live_root, action["aux_target"])
            if action.get("aux_backup"):
                restore_backed_up(backup_dir, aux, action["aux_backup"])
        elif typ == "nvmtl":
            swap_rel = action.get("swap_backup")
            if swap_rel:
                swap_backup = backup_dir / swap_rel
                tool = gpu / "tools" / "nullarc" / "tools" / "nullarc-ctl"
                if tool.is_file() and (swap_backup / "swap-manifest.json").exists():
                    run([str(tool), "rollback", "--backup-dir", str(swap_backup), "--apply"], check=False)
            if action.get("trust_backup"):
                restore_backed_up(backup_dir, root_path(live_root, str(LIVE_REL["nmtrust_kext"])),
                                  action["trust_backup"])
            if action.get("aux_backup"):
                restore_backed_up(backup_dir, root_path(live_root, str(LIVE_REL["auxkc"])),
                                  action["aux_backup"])


def cmd_apply(args: argparse.Namespace) -> int:
    require_root(args.live_root)
    if not args.apply:
        return cmd_check(args)
    manifest = load_manifest(args.gpu_root)
    comps = selected_components(args.components)
    payload = args.gpu_root / "payload"
    for name in comps:
        if name not in manifest["components"]:
            raise SystemExit(f"payload 缺少组件: {name}")
    # preflight payload hashes before touching live files
    for name in comps:
        comp = manifest["components"][name]
        if comp["kind"] == "files":
            for entry in comp["entries"]:
                p = payload / entry["path"]
                if not p.is_file():
                    raise SystemExit(f"payload 缺少文件: {p}")
                if sha256_file(p) != entry["sha256"]:
                    raise SystemExit(f"payload 校验失败: {p}")
        else:
            root = payload / comp["path"]
            if not root.is_dir():
                raise SystemExit(f"payload 缺少 bundle: {root}")
            for rel, expected in comp.get("files", {}).items():
                p = root / rel
                if not p.is_file():
                    raise SystemExit(f"payload bundle 缺少文件: {p}")
                if sha256_file(p) != expected:
                    raise SystemExit(f"payload bundle 校验失败: {p}")
            run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(root)])
            exe = root / comp["executable"]
            if sha256_file(exe) != comp["executable_sha256"]:
                raise SystemExit(f"payload bundle executable 校验失败: {exe}")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = args.gpu_root / "backups" / f"deploy-{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=False)
    manifest_backup = {
        "schema": "nullarc-deploy-backup/1",
        "created_utc": utc_now(),
        "payload_created_utc": manifest.get("created_utc", ""),
        "components": comps,
        "actions": [],
    }
    save_json(backup_dir / "manifest.json", manifest_backup)
    actions = manifest_backup["actions"]
    try:
        for name in comps:
            comp = manifest["components"][name]
            print(f"[apply] {name}")
            if comp["kind"] == "files":
                for entry in comp["entries"]:
                    entry = dict(entry)
                    entry["_payload_path"] = str(payload / entry["path"])
                    state, _ = compare_entry(args.live_root, entry)
                    if state == "OK":
                        continue
                    if state == "UNKNOWN":
                        raise RuntimeError(f"无法读取: {entry['target']}")
                    target = root_path(args.live_root, entry["target"])
                    stored = backup_path(backup_dir, target, f"file-{len(actions)}-{target.name}")
                    actions.append({"type": "file", "target": entry["target"],
                                    "backup": stored, "existed": stored is not None,
                                    "mode": entry["mode"]})
                    save_json(backup_dir / "manifest.json", manifest_backup)
                    atomic_write(target, Path(entry["_payload_path"]).read_bytes(), entry["mode"])
                    actual = entry_sha(target, entry)
                    if actual != expected_entry_digest(entry):
                        raise RuntimeError(f"readback mismatch: {target}")
            elif name == "phxaccel":
                new_actions = apply_phxaccel(args.live_root, payload, backup_dir, comp)
                actions.extend(new_actions)
                save_json(backup_dir / "manifest.json", manifest_backup)
            elif name == "nvmtl":
                new_actions = apply_nvmtl(args.live_root, args.gpu_root, payload, backup_dir, comp)
                actions.extend(new_actions)
                save_json(backup_dir / "manifest.json", manifest_backup)
        print(f"Applied; backup manifest: {backup_dir / 'manifest.json'}")
        return 0
    except BaseException:
        print("Apply failed; rolling back...", file=sys.stderr)
        manifest_backup["failed_utc"] = utc_now()
        save_json(backup_dir / "manifest.json", manifest_backup)
        try:
            rollback_actions(backup_dir, args.live_root, args.gpu_root, actions)
        except BaseException as rollback_exc:
            print(f"ROLLBACK FAILED: {rollback_exc}", file=sys.stderr)
        raise


def cmd_rollback(args: argparse.Namespace) -> int:
    require_root(args.live_root)
    backup_dir = args.backup_dir.expanduser()
    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"找不到备份清单: {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    if not args.apply:
        print(f"Backup: {backup_dir}")
        for action in manifest.get("actions", []):
            print(" ", action.get("type"), action.get("target") or action.get("bundle_target") or "")
        print("Use --apply to restore")
        return 0
    rollback_actions(backup_dir, args.live_root, args.gpu_root, manifest.get("actions", []))
    manifest["rolled_back_utc"] = utc_now()
    save_json(manifest_path, manifest)
    print(f"Rolled back: {backup_dir}")
    return 0


# ---- M2 trial/accept helpers (ported from install-m2-handoff.py) ----

NVRAM = "/usr/sbin/nvram"
COMMIT = "IONVRAM-FORCESYNCNOW-PROPERTY=phxfb"


def installed_payload_matches(live_root: Path, gpu: Path, components: tuple[str, ...]) -> bool:
    manifest = load_manifest(gpu)
    for name in components:
        comp = manifest["components"].get(name)
        if not comp:
            continue
        for _, detail in compare_component(live_root, gpu, comp):
            if not detail.startswith("OK"):
                return False
    return True


def boot_armed() -> bool:
    proc = run([NVRAM, "phxfb-boot"], check=False)
    if proc.returncode == 1 and b"not found" in proc.stderr:
        return False
    if proc.returncode == 0 and proc.stdout.decode().split() == ["phxfb-boot", "1"]:
        return True
    raise SystemExit("Cannot confirm phxfb-boot state. Check NVRAM before restarting.")


def arm_once(flag: Path, paused: Path) -> None:
    if boot_armed():
        if paused.exists():
            print("M2 TRIAL READY. Restart manually.")
            return
        raise SystemExit("A different M2 boot is already armed.")
    moved = flag.exists()
    if moved:
        flag.rename(paused)
    try:
        run([NVRAM, "phxfb-boot=1"])
        run([NVRAM, COMMIT])
        if not boot_armed():
            raise SystemExit("M2 trial write did not persist.")
    except BaseException:
        run([NVRAM, "-d", "phxfb-boot"], check=False)
        run([NVRAM, COMMIT], check=False)
        if boot_armed():
            raise SystemExit("Disarm failed. Check phxfb-boot before restarting.")
        if moved:
            paused.rename(flag)
        raise
    print("M2 TRIAL READY. Restart manually. Automatic re-arm is paused.")


def check_desktop() -> None:
    script = '''ObjC.import("CoreGraphics");
var mode = $.CGDisplayCopyDisplayMode($.CGMainDisplayID());
var width = Number($.CGDisplayModeGetWidth(mode));
var height = Number($.CGDisplayModeGetHeight(mode));
var flags = $.kCGWindowListOptionOnScreenOnly | $.kCGWindowListExcludeDesktopElements;
var windows = ObjC.castRefToObject($.CGWindowListCopyWindowInfo(flags, 0));
var visible = ObjC.deepUnwrap(windows).some(function(w) {
    var b = w.kCGWindowBounds;
    return w.kCGWindowLayer === 0 && w.kCGWindowIsOnscreen && w.kCGWindowAlpha > 0 &&
           b.Width > 0 && b.Height > 0 && b.X < width && b.Y < height &&
           b.X + b.Width > 0 && b.Y + b.Height > 0;
});
[width, height, Number($.CGDisplayModeGetPixelWidth(mode)),
 Number($.CGDisplayModeGetPixelHeight(mode)), Number(visible)].join(" ");'''
    output = subprocess.check_output(["/usr/bin/osascript", "-l", "JavaScript", "-e", script],
                                     timeout=5, text=True)
    width, height, pixels_x, pixels_y, visible = map(int, output.split())
    print(f"Desktop {width}x{height}, backing {pixels_x}x{pixels_y}", flush=True)
    if not (0 < width < pixels_x and 0 < height < pixels_y):
        raise SystemExit("Choose a HiDPI mode in Displays, then retry m2 accept.")
    if not visible:
        raise SystemExit("Show a normal application window on the main display, then retry m2 accept.")


def m2_trial(live_root: Path, gpu_root: Path, accept: bool) -> None:
    if not installed_payload_matches(live_root, gpu_root, ("runtime", "startup")):
        raise SystemExit("Installed runtime/startup files do not match staged payload; run check first.")
    gpu_shared = live_root / "Users/Shared/gpu"
    flag = gpu_shared / "phxboot-m2"
    paused = gpu_shared / "phxboot-m2.trial"
    if (flag.is_symlink() or paused.is_symlink() or flag.is_file() == paused.is_file()
            or (flag.exists() and paused.exists())):
        raise SystemExit("Expected exactly one regular phxboot-m2 or phxboot-m2.trial marker.")
    for stop in (gpu_shared / "phx-off", gpu_shared / "phxboot-off", live_root / "var/db/phxboot.pending"):
        if stop.exists():
            raise SystemExit(f"Startup blocked by {stop}")
    startup = live_root / LIVE_REL["shared"] / "startup"
    runner = ["/usr/bin/python3", "-I", "-B", str(startup / "phx_v2_startup.py"),
              "--config", str(startup / "startup-config.m2.json")]
    state = json.loads(subprocess.check_output(runner + ["--boot-state"], timeout=10))
    desktop = "m2" if accept else "firmware"
    if state.get("desktop") != desktop or not state.get("ready") or state.get("outcome") != "started":
        raise SystemExit(f"This step requires a verified {desktop} desktop.")
    if not accept:
        args = subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.bootargs"], text=True).split()
        if ("-phxfboff" in args or "phxfbhidpitrial=1" not in args
                or not {"phxfbhires", "phxfbhires=1"}.intersection(args)):
            raise SystemExit("Check PhxAMDFB and HiDPI boot arguments.")
        arm_once(flag, paused)
        return
    if flag.exists() and boot_armed():
        print("M2 already armed.")
        return
    if not paused.exists():
        raise SystemExit("No paused trial to accept.")
    check_desktop()
    result = subprocess.run(runner + ["--verify-2d"])
    if result.returncode:
        raise SystemExit("2D check did not pass. Automatic re-arm remains paused.")
    check_desktop()
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PHX_REARM_M2_FLAG": str(paused)}
    print("Checking M2 stability before re-arm...", flush=True)
    result = subprocess.run(["/bin/bash", str(live_root / LIVE_REL["app"] / "phx-m2-rearm.sh")],
                            env=env, stdout=subprocess.PIPE, text=True)
    if result.returncode or "M2 REARM OK" not in result.stdout or not boot_armed():
        raise SystemExit("Health checks skipped re-arm. See /var/log/phx-m2-rearm.log.")
    paused.rename(flag)
    print("M2 ACCEPTED. Healthy-boot re-arm enabled.")


def cmd_m2(args: argparse.Namespace) -> int:
    require_root(args.live_root)
    if args.action == "restore":
        if not args.backup:
            raise SystemExit("m2 restore 需要备份目录")
        args.backup_dir = Path(args.backup)
        if not getattr(args, "apply", False):
            raise SystemExit("m2 restore 需要显式 --apply")
        return cmd_rollback(args)
    if not installed_payload_matches(args.live_root, args.gpu_root, ("runtime", "startup")):
        raise SystemExit("Installed runtime/startup files do not match staged payload; run check first.")
    if args.action == "trial":
        m2_trial(args.live_root, args.gpu_root, False)
    elif args.action == "accept":
        m2_trial(args.live_root, args.gpu_root, True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-root", type=Path, default=DEFAULT_GPU,
                        help="deployment management root (default: ~/gpu)")
    parser.add_argument("--repo-root", type=Path, default=None,
                        help="source repository root (stage only; default auto-detect)")
    parser.add_argument("--live-root", type=Path, default=Path("/"),
                        help="live root prefix (default: /; testing override)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("stage", help="build ~/gpu/payload, deploy.py, and latest nullarc-ctl from repo build")

    p_status = sub.add_parser("status", help="show staged/live summary")
    p_status.set_defaults(func=cmd_status, components=[])

    p_check = sub.add_parser("check", help="read-only comparison payload vs live")
    p_check.add_argument("components", nargs="*", default=["all"])
    p_check.set_defaults(func=cmd_check)

    p_apply = sub.add_parser("apply", help="apply selected components with backup and rollback")
    p_apply.add_argument("components", nargs="*", default=["all"])
    p_apply.add_argument("--apply", action="store_true", help="actually modify live targets")
    p_apply.set_defaults(func=cmd_apply)

    p_rollback = sub.add_parser("rollback", help="rollback a previous apply backup")
    p_rollback.add_argument("backup_dir", type=Path)
    p_rollback.add_argument("--apply", action="store_true", help="actually restore files")
    p_rollback.set_defaults(func=cmd_rollback)

    p_m2 = sub.add_parser("m2", help="M2 trial/accept or restore a backup")
    p_m2.add_argument("action", choices=["trial", "accept", "restore"])
    p_m2.add_argument("--backup", type=Path, help="backup directory for restore")
    p_m2.add_argument("--apply", action="store_true", help="confirm m2 restore")
    p_m2.set_defaults(func=cmd_m2, components=[])

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "stage":
        return stage(args)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
