#!/usr/bin/env python3
"""从模板骨架、锁定依赖、本地 kext 和源文件组装 build/EFI（脱敏）。"""

from __future__ import annotations

import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / ".cache" / "deps"
TEMPLATE = ROOT / "templates" / "EFI"
BUILD = ROOT / "build"
EFI = BUILD / "EFI"
OC = EFI / "OC"
BUILD_KEXTS = BUILD / "kexts"
NULLARC = ROOT / "src" / "kexts" / "nullarc"


def copy_kext(src: Path, dst_root: Path) -> None:
    if not src.is_dir():
        raise SystemExit(f"缺少 kext: {src}")
    dst = dst_root / src.name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)


def require(path: Path, hint: str) -> Path:
    if not path.exists():
        raise SystemExit(f"缺少 {path}；{hint}")
    return path


def build_runtime() -> None:
    runtime = BUILD / "runtime"
    if runtime.exists():
        shutil.rmtree(runtime)
    app_dir = runtime / "Nullarc"
    startup_dir = runtime / "startup"
    app_dir.mkdir(parents=True)
    startup_dir.mkdir(parents=True)

    for src in (
        NULLARC / "tools/launchd/phx-m2-rearm.sh",
        NULLARC / "tools/launchd/phx-zerocopy.sh",
        NULLARC / "tools/launchd/phx-vcn.sh",
        NULLARC / "tools/phx-power-tune/phx-power-tune.sh",
    ):
        require(src, "请运行 git submodule update --init --recursive")
        shutil.copy2(src, app_dir / src.name)
        (app_dir / src.name).chmod(0o755)

    code = (
        "import sys; sys.path.insert(0, '.'); "
        "from tools.nullarc_ctl.lifecycle_ops import render_orchestrator_script; "
        "sys.stdout.write(render_orchestrator_script())"
    )
    orchestrator = subprocess.check_output(
        [sys.executable, "-B", "-c", code], cwd=NULLARC, text=True
    )
    orchestrator_path = app_dir / "nullarc-boot-orchestrator.sh"
    orchestrator_path.write_text(orchestrator)
    orchestrator_path.chmod(0o755)

    startup_py = startup_dir / "phx_v2_startup.py"
    shutil.copy2(require(NULLARC / "tools/phx_v2_startup.py",
                         "请运行 git submodule update --init --recursive"), startup_py)
    patch = require(ROOT / "src/startup/phx_v2_startup.local.patch", "缺少启动补丁")
    patch_bin = shutil.which("patch")
    if not patch_bin:
        raise SystemExit("未找到 patch 命令，无法应用 startup 本地补丁")
    subprocess.run([patch_bin, "-s", "--no-backup-if-mismatch", str(startup_py), str(patch)], check=True)
    startup_py.chmod(0o755)

    for name in ("startup-config.m2.json", "startup-config.trial.json", "pm-gate.conf"):
        shutil.copy2(require(ROOT / "src/startup" / name, "缺少 src/startup 模板"), startup_dir / name)


def build_firmware() -> None:
    fw_src = require(DEPS / "amdgpu_firmware", "请先运行: python3 tools/fetch_deps.py")
    fw_out = BUILD / "firmware"
    if fw_out.exists():
        shutil.rmtree(fw_out)
    fw_out.mkdir(parents=True)
    for src in sorted(fw_src.glob("*.bin")):
        shutil.copy2(src, fw_out / src.name)
    copyright_src = fw_src / "copyright.txt"
    if copyright_src.is_file():
        shutil.copy2(copyright_src, fw_out / "copyright.txt")
    if not (fw_out / "vcn_4_0_2.bin").is_file():
        raise SystemExit("缺少 vcn_4_0_2.bin，请重新运行 fetch_deps.py")


def main() -> int:
    if not (DEPS / "opencore" / ".complete").exists():
        raise SystemExit("缺少上游依赖，请先运行: python3 tools/fetch_deps.py")
    if not TEMPLATE.is_dir():
        raise SystemExit(f"缺少模板目录: {TEMPLATE.relative_to(ROOT)}")
    if not (BUILD_KEXTS / "NMTrust.kext").is_dir() or not (BUILD / "bin/phx-vcnstage").is_file():
        raise SystemExit("缺少本地构建产物，请先运行: python3 tools/build_kexts.py")

    if EFI.exists():
        shutil.rmtree(EFI)
    shutil.copytree(TEMPLATE, EFI, symlinks=True)

    # OpenCore 骨架从锁定依赖重新覆盖，模板只保留脱敏静态文件
    oc = DEPS / "opencore"
    (EFI / "BOOT").mkdir(parents=True, exist_ok=True)
    for sub in ("Drivers", "Tools", "Kexts", "ACPI"):
        target = OC / sub
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(oc / "X64/EFI/BOOT/BOOTx64.efi", EFI / "BOOT/BOOTx64.efi")
    shutil.copy2(oc / "X64/EFI/OC/OpenCore.efi", OC / "OpenCore.efi")
    for drv in ["OpenHfsPlus.efi", "Ps2KeyboardDxe.efi", "OpenRuntime.efi", "ResetNvramEntry.efi"]:
        shutil.copy2(oc / "X64/EFI/OC/Drivers" / drv, OC / "Drivers" / drv)
    shutil.copy2(oc / "X64/EFI/OC/Drivers/OpenCanopy.efi", OC / "Drivers/OpenCanopy.efi")
    shutil.copy2(require(DEPS / "exfatdxe/ExFatDxe.efi", "请先运行 fetch_deps.py"),
                 OC / "Drivers/ExFatDxe.efi")
    shutil.copy2(oc / "X64/EFI/OC/Tools/OpenShell.efi", OC / "Tools/OpenShell.efi")

    res_src = require(
        DEPS / "ocbinarydata_resources/OcBinaryData-c97da35bc2e0f3905c70a99c9e0ff22435cbf0a7/Resources",
        "请先运行 fetch_deps.py",
    )
    for dst, rel in (
        (OC / "Resources/Font", "Font"),
        (OC / "Resources/Image/Acidanthera/Chardonnay", "Image/Acidanthera/Chardonnay"),
    ):
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(res_src / rel, dst)

    # 上游依赖 kext
    upstream = [
        (DEPS / "lilu/Lilu.kext", "Lilu.kext"),
        (DEPS / "virtualsmc/Kexts/VirtualSMC.kext", "VirtualSMC.kext"),
        (DEPS / "virtualsmc/Kexts/SMCBatteryManager.kext", "SMCBatteryManager.kext"),
        (DEPS / "forgedinvariant/ForgedInvariant.kext", "ForgedInvariant.kext"),
        (DEPS / "restrictevents/RestrictEvents.kext", "RestrictEvents.kext"),
        (DEPS / "voodoops2/VoodooPS2Controller.kext", "VoodooPS2Controller.kext"),
        (DEPS / "voodooi2c/VoodooI2C.kext", "VoodooI2C.kext"),
        (DEPS / "voodooi2c/VoodooI2CHID.kext", "VoodooI2CHID.kext"),
        (DEPS / "rtl8111/RealtekRTL8111-V3.0.0/Release/RealtekRTL8111.kext", "RealtekRTL8111.kext"),
        (DEPS / "simplehda/SimpleHDA-Tahoe-v1.0.3-RELEASE/SimpleHDA.kext", "SimpleHDA.kext"),
        (DEPS / "ecenabler/ECEnabler.kext", "ECEnabler.kext"),
        (DEPS / "brightnesskeys/BrightnessKeys.kext", "BrightnessKeys.kext"),
        (DEPS / "airportmtkwlan/AirportMtkWlan.kext", "AirportMtkWlan.kext"),
        (DEPS / "applemcereporterdisabler/AppleMCEReporterDisabler.kext",
         "AppleMCEReporterDisabler.kext"),
    ]
    for src, name in upstream:
        if not src.is_dir():
            raise SystemExit(f"缺少上游 kext: {src}（请先运行 fetch_deps.py）")
        copy_kext(src, OC / "Kexts")
        if (OC / "Kexts" / name).name != name:
            raise SystemExit(f"kext 名称不匹配: {name}")

    # 本地构建/暂存 kext
    local = [
        ("NMTrust.kext", "NMTrust.kext"),
        ("PhxBringup.kext", "PhxBringup.kext"),
        ("PhxCPPC.kext", "PhxCPPC.kext"),
        ("SMCPhxSensor.kext", "SMCPhxSensor.kext"),
        ("WujieXhciIntx.kext", "WujieXhciIntx.kext"),
    ]
    for src_name, name in local:
        copy_kext(require(BUILD_KEXTS / src_name, "请先运行 python3 tools/build_kexts.py"), OC / "Kexts")
        if (OC / "Kexts" / name).name != name:
            raise SystemExit(f"kext 名称不匹配: {name}")

    # ACPI 源 -> build/EFI/OC/ACPI/*.aml
    subprocess.run([sys.executable, str(ROOT / "tools/build_acpi.py")], check=True)

    # config 模板
    shutil.copy2(ROOT / "src/oc/config.plist", OC / "config.plist")

    # 运行时脚本、启动脚本、固件
    build_runtime()
    build_firmware()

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

    print(f"EFI 已组装到 {EFI.relative_to(ROOT)}")
    print(f"运行时脚本在 {BUILD / 'runtime'}，固件在 {BUILD / 'firmware'}，工具在 {BUILD / 'bin'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
