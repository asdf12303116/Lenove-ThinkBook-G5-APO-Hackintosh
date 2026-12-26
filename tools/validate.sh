#!/usr/bin/env bash
# 静态校验：ACPI 编译、ocvalidate、配置引用完整性、模板脱敏与生成目录检查。
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "$(uname -s)" = "Darwin" ]; then
  OCV_NAME=ocvalidate
else
  OCV_NAME=ocvalidate.linux
fi
OCV=".cache/tools/$OCV_NAME"
if [ ! -f "$OCV" ]; then
  OCV=".cache/deps/opencore/Utilities/ocvalidate/$OCV_NAME"
fi
[ -f "$OCV" ] || { echo "缺少 ocvalidate，请先运行 python3 tools/fetch_deps.py，或准备 .cache/tools/$OCV_NAME"; exit 1; }
chmod +x "$OCV" 2>/dev/null || true

echo "[1/4] 编译 ACPI 源文件到 build/EFI/OC/ACPI"
python3 tools/build_acpi.py >/dev/null

echo "[2/4] ocvalidate（源配置与已生成构建）"
"$OCV" src/oc/config.plist
"$OCV" src/oc/config.recovery.plist
if [ -f build/EFI/OC/config.plist ]; then
  "$OCV" build/EFI/OC/config.plist
fi
if [ -f build/EFI-recovery/OC/config.plist ]; then
  "$OCV" build/EFI-recovery/OC/config.plist
fi

echo "[3/4] 配置引用完整性"
python3 - <<'PY'
import plistlib, sys
from pathlib import Path

root = Path('.')

def check_refs(cfg_path: Path, base: Path):
    cfg = plistlib.loads(cfg_path.read_bytes())
    missing = []
    for item in cfg['ACPI']['Add']:
        if item['Enabled'] and not (base / 'OC/ACPI' / item['Path']).is_file():
            missing.append('ACPI/' + item['Path'])
    for item in cfg['UEFI']['Drivers']:
        if item['Enabled'] and not (base / 'OC/Drivers' / item['Path']).is_file():
            missing.append('Drivers/' + item['Path'])
    for item in cfg['Misc']['Tools']:
        if item['Enabled'] and not (base / 'OC/Tools' / item['Path']).is_file():
            missing.append('Tools/' + item['Path'])
    for item in cfg['Kernel']['Add']:
        if not item['Enabled']:
            continue
        bp = item['BundlePath']
        kext = base / 'OC/Kexts' / bp
        ok = kext.is_dir() and (not item['ExecutablePath'] or (kext / item['ExecutablePath']).is_file())
        if not ok:
            missing.append('Kexts/' + bp)
    return missing

checked = 0
for cfg_path in (root / 'build/EFI/OC/config.plist', root / 'build/EFI-recovery/OC/config.plist'):
    if cfg_path.is_file():
        missing = check_refs(cfg_path, cfg_path.parents[1])
        if missing:
            print(f'{cfg_path} 引用了不存在的文件:')
            print('\n'.join('  ' + x for x in missing))
            sys.exit(1)
        print(f'{cfg_path}: 引用完整')
        checked += 1
if not checked:
    print('未发现 build/EFI/OC/config.plist，跳过生成目录引用校验（先运行 build_efi.py）')
PY

echo "[4/4] 模板脱敏与目录边界检查"
python3 - <<'PY'
import plistlib, sys
from pathlib import Path

root = Path('.')
errors = []

# 源配置不得携带个人 SMBIOS
for cfg_path in (root / 'src/oc/config.plist', root / 'src/oc/config.recovery.plist'):
    cfg = plistlib.loads(cfg_path.read_bytes())
    g = cfg['PlatformInfo']['Generic']
    if (g.get('SystemSerialNumber') or g.get('MLB')
            or g.get('SystemUUID') != '00000000-0000-0000-0000-000000000000'
            or g.get('ROM') != b'\0' * 6):
        errors.append(f'{cfg_path} 含有非空 SMBIOS 字段')

# ACPI、config、kext 由 build 生成，不能回到模板目录
if (root / 'templates/EFI/OC/config.plist').exists():
    errors.append('templates/EFI/OC/config.plist 不应被跟踪或生成')
kexts_dir = root / 'templates/EFI/OC/Kexts'
if kexts_dir.exists() and any(kexts_dir.iterdir()):
    errors.append('templates/EFI/OC/Kexts 应为空/不存在')
acpi_dir = root / 'templates/EFI/OC/ACPI'
if acpi_dir.exists() and list(acpi_dir.glob('*.aml')):
    errors.append('templates/EFI/OC/ACPI 不应包含生成的 AML')
if (root / 'EFI').exists():
    errors.append('根目录不应再有 EFI/，请使用 templates/EFI + build/EFI')

if errors:
    print('\n'.join(errors))
    sys.exit(1)
print('模板 SMBIOS 为占位值，templates/EFI 不含生成的配置/Kexts/ACPI')
PY

echo "全部静态校验通过。"
