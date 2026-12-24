#!/usr/bin/env python3
"""用 Ventoy espack 把 EFI（可选带 Recovery）打包成 ESP 磁盘镜像。

默认 A 模式：只打包 build/EFI，Recovery 留在 Ventoy 的 exFAT 数据分区。
加 --with-recovery：B 模式，把 build/recovery/com.apple.recovery.boot 一并打包。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_espack() -> Path:
    name = "espack64.exe" if os.name == "nt" else "espack64"
    candidates = [
        ROOT / ".cache/deps/espack/espack-1.2/tool" / name,
        ROOT / ".cache/deps/espack/espack-1.2" / name,
    ]
    for path in candidates:
        if path.is_file():
            if os.name != "nt":
                os.chmod(path, 0o755)
            return path
    raise SystemExit("未找到 espack，请先运行: python3 tools/fetch_deps.py")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-recovery", action="store_true", help="B 模式：把 Recovery 一起打包进镜像")
    ap.add_argument("--extra-mb", type=int, default=None, help="额外预留空间（默认 A 模式 16 MB，B 模式 1024 MB）")
    ap.add_argument("--label", default="OCEFI", help="ESP 分区卷标")
    ap.add_argument("--mbr", action="store_true", help="使用 MBR 分区表（默认 GPT）")
    ap.add_argument("--output", default=None, help="输出镜像路径")
    args = ap.parse_args()

    efi = BUILD / "EFI"
    if not (efi / "OC/OpenCore.efi").is_file():
        raise SystemExit("缺少 build/EFI，请先运行: python3 tools/personalize.py")
    recovery = BUILD / "recovery" / "com.apple.recovery.boot"
    if args.with_recovery and not (recovery / "BaseSystem.dmg").is_file():
        raise SystemExit("B 模式缺少 build/recovery/com.apple.recovery.boot/BaseSystem.dmg")

    extra = args.extra_mb if args.extra_mb is not None else (1024 if args.with_recovery else 16)
    default_name = "OpenCore-Recovery.img" if args.with_recovery else "OpenCore-EFI.img"
    out = Path(args.output) if args.output else BUILD / default_name
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()

    stage = BUILD / "esp"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    shutil.copytree(efi, stage / "EFI", symlinks=True)
    if args.with_recovery:
        shutil.copytree(recovery, stage / "com.apple.recovery.boot", symlinks=True)

    espack = find_espack()
    cmd = [str(espack), "-r", str(stage), "-l", args.label, "-e", str(extra), "-o", str(out)]
    if args.mbr:
        cmd.insert(1, "-m")
    print("[espack]", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)
    if not out.is_file():
        raise SystemExit(f"espack 未生成镜像: {out}")

    mode = "B（EFI + Recovery）" if args.with_recovery else "A（仅 EFI，Recovery 放 Ventoy exFAT 分区）"
    print(f"模式: {mode}")
    print(f"镜像: {out}")
    print(f"大小: {out.stat().st_size / (1024 * 1024):.1f} MiB")
    print(f"SHA256: {sha256(out)}")
    if not args.with_recovery:
        print("提醒: 把 com.apple.recovery.boot 放到 Ventoy 数据分区根目录；OpenCore 通过 ExFatDxe 读取。")
    print("提醒: 镜像含个人 SMBIOS，不要提交或公开分享。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
