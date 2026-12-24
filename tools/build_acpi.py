#!/usr/bin/env python3
"""用 iasl 把 src/acpi/*.dsl 编译到 EFI/OC/ACPI。可用 IASL 环境变量指定编译器。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "acpi"
OUT = ROOT / "EFI" / "OC" / "ACPI"


def find_iasl() -> str:
    env = os.environ.get("IASL")
    if env:
        return env
    for cand in [
        str(ROOT / ".tools" / "iasl"),
        "iasl",
        str(ROOT / ".cache" / "apt" / "usr" / "bin" / "iasl"),
    ]:
        path = shutil.which(cand) if "/" not in cand else (cand if Path(cand).is_file() else None)
        if path:
            return path
    raise SystemExit("未找到 iasl。请安装 acpica-tools，或设置 IASL=/path/to/iasl")


def main() -> int:
    iasl = find_iasl()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.aml"):
        old.unlink()
    for src in sorted(SRC.glob("*.dsl")):
        prefix = OUT / src.stem
        proc = subprocess.run([iasl, "-p", str(prefix), str(src)], capture_output=True, text=True)
        if proc.returncode != 0 or not prefix.with_suffix(".aml").exists():
            sys.stderr.write(proc.stdout + proc.stderr)
            raise SystemExit(f"iasl 编译失败: {src}")
        # 只允许 legacy Processor 的已知告警，其它告警打印出来
        warnings = [ln for ln in (proc.stdout + proc.stderr).splitlines() if "Warning" in ln]
        other = [ln for ln in warnings if "Legacy Processor()" not in ln and "No parent method" not in ln]
        if other:
            print("\n".join(other))
        print(f"[iasl] {src.name} -> {prefix.with_suffix('.aml').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
