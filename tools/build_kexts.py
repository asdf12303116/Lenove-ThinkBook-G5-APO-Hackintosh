#!/usr/bin/env python3
"""本地编译 nullarc / 仓库 kext 和用户态工具，输出到 build/kexts 与 build/bin。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DEPS = ROOT / ".cache" / "deps"
NULLARC = ROOT / "src" / "kexts" / "nullarc"
KEXT_OUT = BUILD / "kexts"
BIN_OUT = BUILD / "bin"
OBJ_OUT = BUILD / "obj"


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("[run]", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_sdk() -> Path:
    matches = sorted((DEPS / "mackernelsdk").glob("MacKernelSDK-*"))
    for path in matches:
        if (path / "Headers").is_dir() and (path / "Library").is_dir():
            return path
    raise SystemExit("缺少 MacKernelSDK，请先运行: python3 tools/fetch_deps.py")


def require_file(path: Path, hint: str) -> Path:
    if not path.exists():
        raise SystemExit(f"缺少 {path}；{hint}")
    return path


def copy_kext(src: Path, name: str, verify_sig: bool = True) -> None:
    if not src.is_dir():
        raise SystemExit(f"缺少编译出的 kext: {src}")
    dst = KEXT_OUT / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)
    if verify_sig:
        run(["codesign", "--verify", "--deep", "--strict", str(dst)])
    bin_path = dst / "Contents" / "MacOS" / name.removesuffix(".kext")
    if bin_path.is_file():
        print(f"[ok] {name} sha256={sha256(bin_path)}")


def clean_outputs() -> None:
    for path in (KEXT_OUT, BIN_OUT, OBJ_OUT, BUILD / "nvmtl"):
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True, exist_ok=True)


def build_nullarc_kexts(sdk: Path) -> None:
    lilu = require_file(
        DEPS / "lilu_debug" / "Lilu.kext" / "Contents" / "Resources" / "Headers" / "plugin_start.hpp",
        "请先运行 python3 tools/fetch_deps.py",
    ).parents[3]
    vsmc = require_file(
        DEPS / "virtualsmc_debug" / "Kexts" / "VirtualSMC.kext" / "Contents" / "Resources"
        / "VirtualSMCSDK" / "kern_vsmcapi.hpp",
        "请先运行 python3 tools/fetch_deps.py",
    ).parents[5]
    if not (NULLARC / "src/phxbringup/v2/build.sh").is_file():
        raise SystemExit("缺少 nullarc 子模块，请运行: git submodule update --init --recursive")

    run(["sh", str(NULLARC / "src/phxbringup/v2/build.sh"), str(sdk)])
    copy_kext(NULLARC / "src/phxbringup/build/v2-private/PhxBringup.kext", "PhxBringup.kext")
    shutil.rmtree(NULLARC / "src/phxbringup/build", ignore_errors=True)

    run(["sh", str(NULLARC / "src/phxcppc/build.sh"), str(sdk)])
    copy_kext(NULLARC / "src/phxcppc/build/PhxCPPC.kext", "PhxCPPC.kext")
    shutil.rmtree(NULLARC / "src/phxcppc/build", ignore_errors=True)

    out = OBJ_OUT / "nmtrust"
    out.mkdir(parents=True, exist_ok=True)
    run(["sh", str(NULLARC / "src/nmtrust/build.sh"), "--sdk", str(sdk),
         "--lilu", str(lilu), "--out", str(out)])
    copy_kext(out / "NMTrust.kext", "NMTrust.kext")

    out = OBJ_OUT / "smcphx"
    out.mkdir(parents=True, exist_ok=True)
    run(["sh", str(NULLARC / "src/smcphx/build.sh"), "--sdk", str(sdk),
         "--lilu", str(lilu), "--vsmc", str(vsmc), "--out", str(out)])
    copy_kext(out / "SMCPhxSensor.kext", "SMCPhxSensor.kext")


def build_local_kexts(sdk: Path, with_phxaccel: bool) -> None:
    run(["sh", str(ROOT / "src/kexts/WujieXhciIntx/build.sh"), str(sdk)])
    copy_kext(ROOT / "src/kexts/WujieXhciIntx/build/WujieXhciIntx.kext", "WujieXhciIntx.kext")
    shutil.rmtree(ROOT / "src/kexts/WujieXhciIntx/build", ignore_errors=True)

    if with_phxaccel:
        run(["sh", str(NULLARC / "src/phxaccel/build.sh"), str(sdk)])
        copy_kext(NULLARC / "src/phxaccel/build/PhxAccel.kext", "PhxAccel.kext")
        shutil.rmtree(NULLARC / "src/phxaccel/build", ignore_errors=True)


def find_vulkan_include() -> Path:
    matches = sorted((DEPS / "vulkan_headers").glob("Vulkan-Headers-*"))
    for path in matches:
        include = path / "include"
        if (include / "vulkan" / "vulkan.h").is_file():
            return include
    raise SystemExit("缺少 Vulkan-Headers，请先运行: python3 tools/fetch_deps.py")


def find_release_bundle() -> Path:
    matches = sorted((DEPS / "nullarc_release_v0130").glob("nullarc-*/PhxGPU/NVMTLDriver.bundle"))
    for path in matches:
        if (path / "Contents/MacOS/NVMTLDriver").is_file():
            return path
    raise SystemExit("缺少 nullarc v0.13.0 发布包解压结果，请先运行: python3 tools/fetch_deps.py")


def build_nvmtl() -> None:
    source = require_file(NULLARC / "src/nmplugin/NVMTLDevice.m",
                          "请运行 git submodule update --init --recursive")
    if not (NULLARC / "src/common/phx_hw_profiles.c").is_file():
        raise SystemExit("nullarc 子模块缺少 phx_hw_profiles.c")
    vulkan = find_vulkan_include()
    release_bundle = find_release_bundle()
    out = BUILD / "nvmtl"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    bundle = out / "NVMTLDriver.bundle"
    shutil.copytree(release_bundle, bundle, symlinks=True)
    obj = OBJ_OUT / "nvmtl"
    if obj.exists():
        shutil.rmtree(obj)
    obj.mkdir(parents=True)
    driver_new = out / "NVMTLDriver.new"
    env = os.environ.copy()
    env["OUT"] = str(obj)
    env["DRIVER_OUT"] = str(driver_new)
    print("[run] sh src/nmplugin/build.sh", vulkan)
    subprocess.run(["sh", str(NULLARC / "src/nmplugin/build.sh"), str(vulkan)],
                   env=env, check=True)
    shutil.copy2(driver_new, bundle / "Contents/MacOS/NVMTLDriver")
    (bundle / "Contents/MacOS/NVMTLDriver").chmod(0o755)
    run(["codesign", "--force", "--deep", "--sign", "-", str(bundle)])
    run(["codesign", "--verify", "--deep", "--strict", str(bundle)])
    info = subprocess.check_output(["plutil", "-extract", "CFBundleIdentifier",
                                    "raw", "-o", "-", str(bundle / "Contents/Info.plist")],
                                   text=True).strip()
    if info != "com.nullmoth.NVMTLDriver":
        raise SystemExit(f"NVMTLDriver Info.plist identifier unexpected: {info}")
    exe = bundle / "Contents/MacOS/NVMTLDriver"
    cs = subprocess.check_output(["codesign", "-dv", "--verbose=4", str(bundle)],
                                 stderr=subprocess.STDOUT, text=True)
    cdhash = next((line.split("=", 1)[1].strip() for line in cs.splitlines()
                   if line.startswith("CDHash=")), "")
    files = {}
    for path in sorted(bundle.rglob("*")):
        if path.is_file():
            files[str(path.relative_to(bundle))] = sha256(path)
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(NULLARC), "rev-parse", "HEAD"], text=True).strip()
    except subprocess.CalledProcessError:
        commit = ""
    manifest = {
        "schema": "nullarc-nvmtl/1",
        "bundle": "NVMTLDriver.bundle",
        "executable": "Contents/MacOS/NVMTLDriver",
        "executable_sha256": sha256(exe),
        "cdhash": cdhash,
        "identifier": info,
        "source_commit": commit,
        "vulkan_headers": vulkan.parent.name,
        "release_base": release_bundle.parents[2].name,
        "files": files,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"[ok] NVMTLDriver.bundle sha256={sha256(exe)} cdhash={cdhash}")
    print(f"[ok] NVMTL manifest -> {(out / 'manifest.json').relative_to(ROOT)}")


def build_tools() -> None:
    cxx = shutil.which("clang++") or "/usr/bin/clang++"
    cc = shutil.which("clang") or "/usr/bin/clang"

    vcnstage = BIN_OUT / "phx-vcnstage"
    run([cxx, "-std=c++17", "-O2", "-I", str(NULLARC / "src/amd"),
         str(ROOT / "src/tools/phx-vcnstage/phx-vcnstage.cpp"),
         str(NULLARC / "src/amd/rdna3_vcn_firmware.cpp"),
         "-framework", "IOKit", "-framework", "CoreFoundation",
         "-o", str(vcnstage)])
    vcnstage.chmod(0o755)
    print(f"[ok] phx-vcnstage sha256={sha256(vcnstage)}")

    boot = BIN_OUT / "phx_boot_bringup"
    run([cc, "-O2", "-Wall", "-Wextra", str(NULLARC / "tools/phxctl/phx_boot_bringup.c"),
         "-framework", "IOKit", "-framework", "CoreFoundation", "-o", str(boot)])
    boot.chmod(0o755)
    print(f"[ok] phx_boot_bringup sha256={sha256(boot)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-phxaccel", action="store_true",
                    help="同时构建系统侧 PhxAccel.kext 到 build/kexts/（不放进 EFI）")
    ap.add_argument("--with-nvmtl", action="store_true",
                    help="同时构建系统侧 15bf NVMTLDriver.bundle 到 build/nvmtl/")
    args = ap.parse_args()

    if not (DEPS / "opencore" / ".complete").exists():
        raise SystemExit("缺少上游依赖，请先运行: python3 tools/fetch_deps.py")

    sdk = find_sdk()
    clean_outputs()
    build_nullarc_kexts(sdk)
    build_local_kexts(sdk, args.with_phxaccel)
    build_tools()
    if args.with_nvmtl:
        build_nvmtl()
    print(f"完成：kext 已输出到 {KEXT_OUT.relative_to(ROOT)}，工具已输出到 {BIN_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
