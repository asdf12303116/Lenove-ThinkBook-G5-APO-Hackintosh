#!/usr/bin/env python3
"""把脱敏 EFI 模板复制到 build/EFI，并注入本机唯一的 SMBIOS 三码。"""

from __future__ import annotations

import argparse
import os
import plistlib
import secrets
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "EFI"
BUILD = ROOT / "build"
TARGET = BUILD / "EFI"
MODEL = "MacBookPro16,1"


def find_macserial() -> Path:
    suffix = "" if sys.platform == "darwin" else ".linux"
    cands = [
        ROOT / ".cache/tools" / f"macserial{suffix}",
        ROOT / ".cache/deps/opencore/Utilities/macserial" / f"macserial{suffix}",
    ]
    for p in cands:
        if p.is_file():
            os.chmod(p, 0o755)
            return p
    raise SystemExit("未找到 macserial，请先运行: python3 tools/fetch_deps.py")


def find_ocvalidate() -> Path | None:
    suffix = "" if sys.platform == "darwin" else ".linux"
    for p in [
        ROOT / ".cache/tools" / f"ocvalidate{suffix}",
        ROOT / ".cache/deps/opencore/Utilities/ocvalidate" / f"ocvalidate{suffix}",
    ]:
        if p.is_file():
            os.chmod(p, 0o755)
            return p
    return None


def generate_identity() -> dict:
    out = subprocess.check_output([str(find_macserial()), "-m", MODEL, "-g", "-n", "1"], text=True)
    parts = [p.strip() for p in out.strip().split("|")]
    if len(parts) < 2:
        raise SystemExit(f"无法解析 macserial 输出: {out!r}")
    serial, mlb = parts[0], parts[1]
    rom = bytearray(secrets.token_bytes(6))
    rom[0] = (rom[0] & 0xFC) | 0x02  # 本地管理单播 MAC
    return {"serial": serial, "mlb": mlb, "uuid": str(uuid.uuid4()), "rom": bytes(rom)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="保留 build/EFI 中已有的个人配置，不重新生成")
    ap.add_argument("--profile", choices=("daily", "recovery"), default="daily",
                    help="EFI profile: daily (installed ESP, strict AMFI + nullarc) or recovery (Ventoy/USB base)")
    args = ap.parse_args()

    target = BUILD / ("EFI" if args.profile == "daily" else "EFI-recovery")
    cfg_path = target / "OC" / "config.plist"
    if args.keep and cfg_path.exists():
        print(f"保留已有个人配置: {cfg_path.relative_to(ROOT)}")
    else:
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(TEMPLATE, target, symlinks=True)
        if args.profile == "recovery":
            shutil.copy2(ROOT / "src/oc/config.recovery.plist", cfg_path)
            recovery_cfg = plistlib.loads(cfg_path.read_bytes())
            needed = {item["BundlePath"].split("/", 1)[0] for item in recovery_cfg["Kernel"]["Add"]
                      if item.get("Enabled")}
            kdir = target / "OC" / "Kexts"
            for p in sorted(kdir.iterdir()):
                if p.is_dir() and p.name.endswith(".kext") and p.name not in needed:
                    shutil.rmtree(p)
            amfipass = ROOT / ".cache/deps/amfipass/AMFIPass.kext"
            if not amfipass.is_dir():
                raise SystemExit("Recovery profile 需要 AMFIPass.kext，请先运行: python3 tools/fetch_deps.py")
            shutil.copytree(amfipass, kdir / "AMFIPass.kext", symlinks=True)
        cfg = plistlib.loads(cfg_path.read_bytes())
        ident = generate_identity()
        g = cfg["PlatformInfo"]["Generic"]
        g["SystemProductName"] = MODEL
        g["SystemSerialNumber"] = ident["serial"]
        g["MLB"] = ident["mlb"]
        g["SystemUUID"] = ident["uuid"]
        g["ROM"] = ident["rom"]
        cfg_path.write_bytes(plistlib.dumps(cfg, sort_keys=False))
        smbios_name = "SMBIOS.txt" if args.profile == "daily" else "SMBIOS-recovery.txt"
        (BUILD / smbios_name).write_text(
            f"Profile: {args.profile}\nModel: {MODEL}\nSerial: {ident['serial']}\nMLB: {ident['mlb']}\n"
            f"UUID: {ident['uuid']}\nROM: {ident['rom'].hex()}\n"
        )
        print(f"已生成新的 SMBIOS 并写入 {cfg_path.relative_to(ROOT)}")
        print(f"  Serial: {ident['serial']}")
        print(f"  MLB   : {ident['mlb']}")
        print(f"  UUID  : {ident['uuid']}")
        print(f"  ROM   : {ident['rom'].hex()}")

    ocv = find_ocvalidate()
    if ocv:
        res = subprocess.run([str(ocv), str(cfg_path)], text=True, capture_output=True)
        print(res.stdout.strip())
        if res.returncode != 0:
            sys.stderr.write(res.stderr)
            return res.returncode
    print(f"可写入 U 盘的 EFI 位于: {target.relative_to(ROOT)}")
    print("注意: build/ 含个人 SMBIOS，已被 .gitignore 忽略，不要提交或公开分享。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
