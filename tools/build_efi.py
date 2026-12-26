#!/usr/bin/env python3
"""从锁定的上游依赖、ACPI 源文件和 config 模板组装 EFI/（脱敏模板）。"""

from __future__ import annotations

import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / ".cache" / "deps"
EFI = ROOT / "EFI"
OC = EFI / "OC"

# Repo-pinned daily-profile kexts. They are tracked under EFI/OC/Kexts because their upstream
# release assets are not fetched by fetch_deps.py; preserve them across a template rebuild.
PRESERVED_KEXTS = (
    "NMTrust.kext",
    "PhxBringup.kext",
    "PhxCPPC.kext",
    "SMCPhxSensor.kext",
    "SimpleHDA.kext",
    "SMCBatteryManager.kext",
    "ECEnabler.kext",
    "AirportMtkWlan.kext",
    "BrightnessKeys.kext",
)


def copy_kext(src: Path, dst_root: Path) -> None:
    if not src.is_dir():
        raise SystemExit(f"缺少 kext: {src}")
    dst = dst_root / src.name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)


def main() -> int:
    if not (DEPS / "opencore" / ".complete").exists():
        raise SystemExit("缺少上游依赖，请先运行: python3 tools/fetch_deps.py")

    # 保存仓库固定的日常 profile kext（不随 deps 重新生成）
    preserved_tmp = tempfile.TemporaryDirectory(prefix="nullarc-kexts-")
    preserved_root = Path(preserved_tmp.name)
    for name in PRESERVED_KEXTS:
        src = EFI / "OC" / "Kexts" / name
        if not src.is_dir():
            raise SystemExit(f"缺少仓库固定的 kext: EFI/OC/Kexts/{name}")
        shutil.copytree(src, preserved_root / name, symlinks=True)

    # 清理生成目录（保留由 build-acpi 生成的内容稍后重建）
    for sub in ["BOOT", "OC/Drivers", "OC/Tools", "OC/Kexts", "OC/Resources"]:
        target = EFI / sub
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
    for name in PRESERVED_KEXTS:
        shutil.copytree(preserved_root / name, EFI / "OC" / "Kexts" / name, symlinks=True)
    preserved_tmp.cleanup()

    oc = DEPS / "opencore"
    shutil.copy2(oc / "X64/EFI/BOOT/BOOTx64.efi", EFI / "BOOT/BOOTx64.efi")
    shutil.copy2(oc / "X64/EFI/OC/OpenCore.efi", OC / "OpenCore.efi")

    for drv in ["OpenHfsPlus.efi", "Ps2KeyboardDxe.efi", "OpenRuntime.efi", "ResetNvramEntry.efi"]:
        shutil.copy2(oc / "X64/EFI/OC/Drivers" / drv, OC / "Drivers" / drv)
    shutil.copy2(oc / "X64/EFI/OC/Drivers/OpenCanopy.efi", OC / "Drivers/OpenCanopy.efi")
    shutil.copy2(DEPS / "exfatdxe" / "ExFatDxe.efi", OC / "Drivers/ExFatDxe.efi")
    shutil.copy2(oc / "X64/EFI/OC/Tools/OpenShell.efi", OC / "Tools/OpenShell.efi")

    res_src = DEPS / "ocbinarydata_resources" / "OcBinaryData-c97da35bc2e0f3905c70a99c9e0ff22435cbf0a7" / "Resources"
    shutil.copytree(res_src / "Font", OC / "Resources/Font")
    shutil.copytree(res_src / "Image/Acidanthera/Chardonnay", OC / "Resources/Image/Acidanthera/Chardonnay")

    kexts = [
        (DEPS / "lilu" / "Lilu.kext", "Lilu.kext"),
        (DEPS / "virtualsmc" / "Kexts/VirtualSMC.kext", "VirtualSMC.kext"),
        (DEPS / "forgedinvariant" / "ForgedInvariant.kext", "ForgedInvariant.kext"),
        (DEPS / "restrictevents" / "RestrictEvents.kext", "RestrictEvents.kext"),
        (DEPS / "voodoops2" / "VoodooPS2Controller.kext", "VoodooPS2Controller.kext"),
        (DEPS / "voodooi2c" / "VoodooI2C.kext", "VoodooI2C.kext"),
        (DEPS / "voodooi2c" / "VoodooI2CHID.kext", "VoodooI2CHID.kext"),
        (DEPS / "rtl8111" / "RealtekRTL8111-V3.0.0/Release/RealtekRTL8111.kext", "RealtekRTL8111.kext"),
        (ROOT / "src/kexts/AppleMCEReporterDisabler.kext", "AppleMCEReporterDisabler.kext"),
        (ROOT / "src/kexts/WujieXhciIntx.kext", "WujieXhciIntx.kext"),
    ]
    for src, name in kexts:
        copy_kext(src, OC / "Kexts")
        if (OC / "Kexts" / name).name != name:
            raise SystemExit(f"kext 名称不匹配: {name}")

    # ACPI 源 -> AML（需要 iasl）
    subprocess.run([sys.executable, str(ROOT / "tools/build_acpi.py")], check=True)

    # config 模板
    shutil.copy2(ROOT / "src/oc/config.plist", OC / "config.plist")

    # 校验配置引用的文件真实存在
    cfg = plistlib.loads((OC / "config.plist").read_bytes())
    missing = []
    for item in cfg["ACPI"]["Add"]:
        if item["Enabled"] and not (OC / "ACPI" / item["Path"]).is_file():
            missing.append(f"ACPI/{item['Path']}")
    for item in cfg["UEFI"]["Drivers"]:
        if item["Enabled"] and not (OC / "Drivers" / item["Path"]).is_file():
            missing.append(f"Drivers/{item['Path']}")
    for item in cfg["Misc"]["Tools"]:
        if item["Enabled"] and not (OC / "Tools" / item["Path"]).is_file():
            missing.append(f"Tools/{item['Path']}")
    for item in cfg["Kernel"]["Add"]:
        if not item["Enabled"]:
            continue
        base = OC / "Kexts" / item["BundlePath"]
        if not base.is_dir():
            missing.append(f"Kexts/{item['BundlePath']}")
        elif item["ExecutablePath"] and not (base / item["ExecutablePath"]).is_file():
            missing.append(f"Kexts/{item['BundlePath']}/{item['ExecutablePath']}")
    if missing:
        raise SystemExit("配置引用了不存在的文件:\n  " + "\n  ".join(missing))

    print(f"EFI 模板已组装到 {EFI.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
