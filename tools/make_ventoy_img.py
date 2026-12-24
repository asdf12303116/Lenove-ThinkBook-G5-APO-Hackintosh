#!/usr/bin/env python3
"""生成 Ventoy 用的 GPT ESP 磁盘镜像。

默认：GPT + FAT16（espack，额外 128 MiB），输出 build/OpenCore-EFI.img。
--fat32：GPT + FAT32（mkfs.vfat + mcopy + sgdisk），输出 build/OpenCore-EFI-fat32.img。
--with-recovery：把 build/recovery/com.apple.recovery.boot 一并打包（B 模式）。

默认 A 模式只打包 build/EFI，Recovery 留在 Ventoy 的 exFAT 数据分区。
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
SECTOR = 512
GPT_START_SECTOR = 2048
GPT_BACKUP_SECTORS = 2048


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_espack() -> Path:
    name = "espack64.exe" if os.name == "nt" else "espack64"
    for path in [
        ROOT / ".cache/deps/espack/espack-1.2/tool" / name,
        ROOT / ".cache/deps/espack/espack-1.2" / name,
    ]:
        if path.is_file():
            if os.name != "nt":
                os.chmod(path, 0o755)
            return path
    raise SystemExit("未找到 espack，请先运行: python3 tools/fetch_deps.py")


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(
            f"缺少 {name}。FAT32 备用镜像需要: sudo apt install dosfstools mtools gdisk"
        )
    return path


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def build_fat16(stage: Path, out: Path, label: str, extra_mb: int) -> None:
    espack = find_espack()
    cmd = [str(espack), "-r", str(stage), "-l", label, "-e", str(extra_mb), "-o", str(out)]
    print("[espack]", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)
    if not out.is_file():
        raise SystemExit(f"espack 未生成镜像: {out}")


def build_fat32(stage: Path, out: Path, label: str, size_mb: int) -> None:
    mkfs = require_tool("mkfs.vfat")
    mcopy = require_tool("mcopy")
    sgdisk = require_tool("sgdisk")
    dd = require_tool("dd")

    work = BUILD / "esp-fat32"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    part = work / "part.img"

    # 260 MiB + 4 KiB 簇可满足 FAT32 的最小簇数要求
    with part.open("wb") as f:
        f.truncate(size_mb * 1024 * 1024)
    run([mkfs, "-F", "32", "-s", "8", "-n", label, str(part)])
    for item in sorted(stage.iterdir()):
        run([mcopy, "-i", str(part), "-s", str(item), "::/"])

    part_bytes = part.stat().st_size
    if part_bytes % SECTOR:
        raise SystemExit("FAT32 分区大小未按 512 字节对齐")
    part_sectors = part_bytes // SECTOR
    total_bytes = (GPT_START_SECTOR + part_sectors + GPT_BACKUP_SECTORS) * SECTOR
    with out.open("wb") as f:
        f.truncate(total_bytes)

    run([
        sgdisk,
        "-n", f"1:{GPT_START_SECTOR}:+{part_sectors}",
        "-t", "1:ef00",
        "-c", f"1:{label}",
        str(out),
    ])
    run([
        dd, f"if={part}", f"of={out}", "bs=512",
        f"seek={GPT_START_SECTOR}", "conv=notrunc", "status=none",
    ])
    shutil.rmtree(work)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fat32", action="store_true", help="生成 GPT + FAT32 备用镜像（默认 GPT + FAT16）")
    ap.add_argument("--with-recovery", action="store_true", help="B 模式：把 Recovery 一起打包进镜像")
    ap.add_argument("--extra-mb", type=int, default=None, help="FAT16 额外预留空间（默认 A 128 MiB，B 1024 MiB）")
    ap.add_argument("--size-mb", type=int, default=None, help="FAT32 分区大小（默认 A 260 MiB，B 2048 MiB）")
    ap.add_argument("--label", default="OCEFI", help="ESP 分区卷标")
    ap.add_argument("--output", default=None, help="输出镜像路径")
    args = ap.parse_args()

    efi = BUILD / "EFI"
    if not (efi / "OC/OpenCore.efi").is_file():
        raise SystemExit("缺少 build/EFI，请先运行: python3 tools/personalize.py")
    recovery = BUILD / "recovery" / "com.apple.recovery.boot"
    if args.with_recovery and not (recovery / "BaseSystem.dmg").is_file():
        raise SystemExit("B 模式缺少 build/recovery/com.apple.recovery.boot/BaseSystem.dmg")

    if args.fat32:
        default_name = "OpenCore-Recovery-fat32.img" if args.with_recovery else "OpenCore-EFI-fat32.img"
        size_mb = args.size_mb if args.size_mb is not None else (2048 if args.with_recovery else 260)
    else:
        default_name = "OpenCore-Recovery.img" if args.with_recovery else "OpenCore-EFI.img"
        extra_mb = args.extra_mb if args.extra_mb is not None else (1024 if args.with_recovery else 128)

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

    if args.fat32:
        build_fat32(stage, out, args.label, size_mb)
        fs_desc = f"GPT + FAT32（{size_mb} MiB 分区，4 KiB 簇）"
    else:
        build_fat16(stage, out, args.label, extra_mb)
        fs_desc = f"GPT + FAT16（额外 {extra_mb} MiB）"

    mode = "B（EFI + Recovery）" if args.with_recovery else "A（仅 EFI，Recovery 放 Ventoy exFAT 分区）"
    print(f"模式: {mode} / {fs_desc}")
    print(f"镜像: {out}")
    print(f"大小: {out.stat().st_size / (1024 * 1024):.1f} MiB")
    print(f"SHA256: {sha256(out)}")
    if not args.with_recovery:
        print("提醒: 把 com.apple.recovery.boot 放到 Ventoy 数据分区根目录；OpenCore 通过 ExFatDxe 读取。")
    print("提醒: 镜像含个人 SMBIOS，不要提交或公开分享。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
