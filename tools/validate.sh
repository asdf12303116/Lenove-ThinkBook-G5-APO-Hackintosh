#!/usr/bin/env bash
# 静态校验：ACPI 编译、ocvalidate、配置引用完整性、模板脱敏检查。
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

echo "[1/4] 编译 ACPI 源文件"
python3 tools/build_acpi.py >/dev/null

echo "[2/4] ocvalidate（脱敏模板）"
"$OCV" EFI/OC/config.plist
"$OCV" src/oc/config.recovery.plist

if [ -f build/EFI/OC/config.plist ]; then
  echo "[3/4] ocvalidate（个人构建）"
  "$OCV" build/EFI/OC/config.plist
  if [ -f build/EFI-recovery/OC/config.plist ]; then
    "$OCV" build/EFI-recovery/OC/config.plist
  fi
else
  echo "[3/4] 未发现 build/EFI/OC/config.plist，跳过个人构建校验"
fi

echo "[4/4] 配置引用与脱敏检查"
python3 - <<'PY'
import plistlib, sys
from pathlib import Path
root=Path('.')

def check_refs(cfg_path, extra_roots):
    cfg=plistlib.loads(Path(cfg_path).read_bytes())
    missing=[]
    for item in cfg['ACPI']['Add']:
        if item['Enabled'] and not (root/'EFI/OC/ACPI'/item['Path']).is_file(): missing.append('ACPI/'+item['Path'])
    for item in cfg['UEFI']['Drivers']:
        if item['Enabled'] and not (root/'EFI/OC/Drivers'/item['Path']).is_file(): missing.append('Drivers/'+item['Path'])
    for item in cfg['Misc']['Tools']:
        if item['Enabled'] and not (root/'EFI/OC/Tools'/item['Path']).is_file(): missing.append('Tools/'+item['Path'])
    for item in cfg['Kernel']['Add']:
        if not item['Enabled']: continue
        bp=item['BundlePath']
        base=root/'EFI/OC/Kexts'/bp
        ok=base.is_dir() and (not item['ExecutablePath'] or (base/item['ExecutablePath']).is_file())
        if not ok:
            for extra in extra_roots:
                eb=extra/bp
                if eb.is_dir() and (not item['ExecutablePath'] or (eb/item['ExecutablePath']).is_file()):
                    ok=True; break
        if not ok: missing.append('Kexts/'+bp)
    return cfg, missing

cfg, missing = check_refs('EFI/OC/config.plist', [])
if missing:
    print('配置引用了不存在的文件:'); print('\n'.join('  '+x for x in missing)); sys.exit(1)
g=cfg['PlatformInfo']['Generic']
if g.get('SystemSerialNumber') or g.get('MLB') or g.get('SystemUUID')!='00000000-0000-0000-0000-000000000000' or g.get('ROM')!=b'\0'*6:
    print('模板 config.plist 含有非空 SMBIOS 字段，拒绝继续'); sys.exit(1)

_, missing_r = check_refs('src/oc/config.recovery.plist', [root/'.cache/deps/amfipass'])
if missing_r:
    print('Recovery 配置引用了不存在的文件:'); print('\n'.join('  '+x for x in missing_r)); sys.exit(1)
print('引用完整，模板 SMBIOS 为占位值')
PY

echo "全部静态校验通过。"
