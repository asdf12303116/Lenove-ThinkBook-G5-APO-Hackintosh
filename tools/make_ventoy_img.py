#!/usr/bin/env python3
"""生成 Ventoy 用的 GPT FAT16 ESP 磁盘镜像。

默认打包 build/EFI-recovery（Recovery profile），也可用 --profile daily 打包 build/EFI，
输出 build/OpenCore-EFI.img（espack，额外 128 MiB）。
Recovery 留在 Ventoy 的 exFAT 数据分区，由 OpenCore 的 ExFatDxe.efi 读取。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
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
    for path in [
        ROOT / ".cache/tools" / name,
        ROOT / ".cache/deps/espack/espack-1.2/tool" / name,
        ROOT / ".cache/deps/espack/espack-1.2" / name,
    ]:
        if path.is_file():
            if os.name != "nt":
                os.chmod(path, 0o755)
            return path
    raise SystemExit("未找到 espack，请先运行: python3 tools/fetch_deps.py")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extra-mb", type=int, default=128, help="额外预留空间（默认 128 MiB）")
    ap.add_argument("--label", default="OCEFI", help="ESP 分区卷标")
    ap.add_argument("--profile", choices=("daily", "recovery"), default="recovery",
                    help="EFI profile: recovery（默认，Ventoy/Recovery）或 daily（内置 ESP）")
    ap.add_argument("--output", default=None, help="输出镜像路径（默认 build/OpenCore-EFI.img）")
    args = ap.parse_args()

    efi = BUILD / ("EFI" if args.profile == "daily" else "EFI-recovery")
    if not (efi / "OC/OpenCore.efi").is_file():
        cmd_hint = "python3 tools/personalize.py" + ("" if args.profile == "daily" else " --profile recovery")
        raise SystemExit(f"缺少 build/{efi.name}，请先运行: {cmd_hint}")

    out = Path(args.output) if args.output else BUILD / "OpenCore-EFI.img"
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

    espack = find_espack()
    cmd = [str(espack), "-r", str(stage), "-l", args.label, "-e", str(args.extra_mb), "-o", str(out)]
    print("[espack]", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)
    if not out.is_file():
        raise SystemExit(f"espack 未生成镜像: {out}")

    print(f"模式: A（仅 EFI，Recovery 放 Ventoy exFAT 分区） / GPT + FAT16（额外 {args.extra_mb} MiB）")
    print(f"镜像: {out}")
    print(f"大小: {out.stat().st_size / (1024 * 1024):.1f} MiB")
    print(f"SHA256: {sha256(out)}")
    print("提醒: 把 com.apple.recovery.boot 放到 Ventoy 数据分区根目录；OpenCore 通过 ExFatDxe 读取。")
    print("提醒: 镜像含个人 SMBIOS，不要提交或公开分享。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
