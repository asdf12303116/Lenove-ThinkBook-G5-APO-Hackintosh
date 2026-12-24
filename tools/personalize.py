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
    cands = [
        ROOT / ".cache/tools/macserial.linux",
        ROOT / ".cache/tools/macserial",
        ROOT / ".cache/deps/opencore/Utilities/macserial/macserial.linux",
        ROOT / ".cache/deps/opencore/Utilities/macserial/macserial",
    ]
    for p in cands:
        if p.is_file():
            os.chmod(p, 0o755)
            return p
    raise SystemExit("未找到 macserial，请先运行: python3 tools/fetch_deps.py")


def find_ocvalidate() -> Path | None:
    for p in [
        ROOT / ".cache/tools/ocvalidate.linux",
        ROOT / ".cache/tools/ocvalidate",
        ROOT / ".cache/deps/opencore/Utilities/ocvalidate/ocvalidate.linux",
        ROOT / ".cache/deps/opencore/Utilities/ocvalidate/ocvalidate",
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
    args = ap.parse_args()

    cfg_path = TARGET / "OC" / "config.plist"
    if args.keep and cfg_path.exists():
        print(f"保留已有个人配置: {cfg_path.relative_to(ROOT)}")
    else:
        if TARGET.exists():
            shutil.rmtree(TARGET)
        shutil.copytree(TEMPLATE, TARGET, symlinks=True)
        cfg = plistlib.loads(cfg_path.read_bytes())
        ident = generate_identity()
        g = cfg["PlatformInfo"]["Generic"]
        g["SystemProductName"] = MODEL
        g["SystemSerialNumber"] = ident["serial"]
        g["MLB"] = ident["mlb"]
        g["SystemUUID"] = ident["uuid"]
        g["ROM"] = ident["rom"]
        cfg_path.write_bytes(plistlib.dumps(cfg, sort_keys=False))
        (BUILD / "SMBIOS.txt").write_text(
            f"Model: {MODEL}\nSerial: {ident['serial']}\nMLB: {ident['mlb']}\n"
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
    print(f"可写入 U 盘的 EFI 位于: {TARGET.relative_to(ROOT)}")
    print("注意: build/ 含个人 SMBIOS，已被 .gitignore 忽略，不要提交或公开分享。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
