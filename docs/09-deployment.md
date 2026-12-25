# 目标机部署目录与清理记录

本文件记录 **Lenovo ThinkBook 16 G5+ APO（Ryzen 7 7840H / Radeon 780M `1002:15bf`）** 上 OpenCore EFI 与 nullarc 部署目录的对应关系、2026-12-25 的清理结果以及待 root 执行的步骤。只记录脱敏信息，不包含 SMBIOS 序列号/MLB/UUID/ROM。

## 1. 目录映射

| 资产 | 仓库/源 | 目标机位置 | 说明 |
| --- | --- | --- | --- |
| 日常 OpenCore 配置源 | `src/oc/config.plist` | — | 脱敏 daily profile |
| 日常 OpenCore 配置模板 | `EFI/OC/config.plist`（由 `build_efi.py` 复制） | `/Volumes/ESP/EFI/OC/config.plist`（由 `personalize.py` 注入本机 SMBIOS） | 个人 SMBIOS 只在 `build/EFI` 与 ESP |
| Recovery OpenCore 配置源 | `src/oc/config.recovery.plist` | — | Recovery/Ventoy profile |
| Recovery 个人 EFI | `personalize.py --profile recovery` → `build/EFI-recovery` | Ventoy 的 `OpenCore-EFI.img` | `make_ventoy_img.py --profile recovery`（默认） |
| ACPI 源/产物 | `src/acpi/*.dsl` → `EFI/OC/ACPI/*.aml` | `/Volumes/ESP/EFI/OC/ACPI/` | 三张 SSDT |
| EFI Kexts | `EFI/OC/Kexts/` | `/Volumes/ESP/EFI/OC/Kexts/` | daily 不含 AMFIPass / AirportMtkBt* |
| 个人化构建产物 | `build/EFI`、`build/SMBIOS.txt` | — | 已被 `.gitignore` 忽略，不提交 |
| nullarc 运维工具 | 固定副本（v0.13.0 source 本地补丁） | `~/gpu/tools/`（`nullarc-ctl`、`nullarc_ctl/`、`security/gen-cdhash-manifest.py`、`phxctl/phx_boot_bringup`） | 不再是指向源树的符号链接 |
| 官方发布物 | 官方 release tarball/清单 | `~/gpu/release/` | 只保留官方 `nullarc-v0.13.0-macos26-x86_64.tar.gz`、`SHA256SUMS.txt`、`MANIFEST.txt`、`RELEASE_NOTES.md` |
| 运行时 staging | — | `~/gpu/staging/` → `/Users/Shared/phx-v2/` | `startup/`、`gpu/phxctl/phx_boot_bringup`、`gpu/fw/` |
| 固件 | — | `~/gpu/staging/gpu/fw/` → `/Users/Shared/phx-v2/gpu/fw/` | 9 个启动固件 + `vcn_4_0_2.bin` + `LICENSE.amdgpu.txt`；VCN 运行时另需 `/Library/Application Support/Nullarc/` |
| 配置副本 | — | `~/gpu/config/` | `config.daily.plist`、`config.recovery.plist`、`nvmtl-allow.txt`、`local.nullarc.conf` |
| 备份 | — | `~/gpu/backups/`（含 `pre-clean-20261225-175302/`） | 清理前 ESP 全量、仓库 EFI/旧配置、旧布局清单 |
| 状态记录 | — | `~/gpu/state/` | `deployment.json`、`efi-config-audit-{before,after}.json` |
| 旧内容归档 | — | `~/gpu/archive/20261225-175302/` 与 `~/gpu/archive/esp-kexts-20261225-175302/` | 源树副本、startup-local、usb-test、手工兼容包、移除的 ESP kext 与 `._*` |
| 系统驱动 | 官方 release 的 `PhxGPU`、`Library/Extensions` | `/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU`、`/Library/GPUBundles`、`/Library/Extensions`、`/Library/KernelCollections/AuxiliaryKernelExtensions.kc` | 系统固定路径 |
| 后台服务 | — | `/Library/LaunchDaemons/local.nullarc.boot.plist`、`/Library/Application Support/Nullarc/nullarc-boot-orchestrator.sh`、`/Library/Preferences/local.nullarc.conf` | 仅 orchestrator 已安装，phase 资产见第 4 节 |

## 2. 两份 EFI profile

| 项目 | daily（内置 ESP） | recovery（Ventoy/安装介质） |
| --- | --- | --- |
| 配置源 | `src/oc/config.plist` | `src/oc/config.recovery.plist` |
| 安全 | 严格 AMFI：无 `AMFIPass.kext`、无 `amfi=0x80`/`amfi_get_out_of_my_way=0x1`/`-amfipassbeta`、无 `phxdebug=1` | 保留 `AMFIPass.kext` + `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` |
| SIP | `csr-active-config=03080000`（0x803） | `7F080000` |
| nullarc kexts | `NMTrust`（紧跟 Lilu）、`PhxBringup`（MinKernel 25.0.0）、`SMCPhxSensor` | 无 |
| Wi-Fi | `AirportMtkWlan.kext` 启用 | 无 |
| 蓝牙 MTK | `AirportMtkBtPatcher`/`AirportMtkBtFw` 已从配置与 Kexts 移除 | 无 |
| boot-args | `-v keepsyms=1 debug=0x100 revpatch=cpuname,sbvmm ipc_control_port_options=0 bt_pcie_srs=1 bt-transport-override=0 phx780m=1 phx_uma_vram=2` | Recovery 旧参数 |
| DeviceProperties | 空（不使用 device-id 伪装） | 空 |

## 3. 2026-12-25 ESP 清理记录

挂载点：`/Volumes/ESP`（`disk0s1`）。

- **清理前备份**：`~/gpu/backups/pre-clean-20261225-175302/ESP/EFI`（含原 `PlatformInfo` 个人身份）。原配置的脱敏审计见 `~/gpu/state/efi-config-audit-before.json`。
- **修改内容**（保留原 `PlatformInfo` 个人字段）：
  1. `csr-active-config`：`7f080000`（0x87f）→ `03080000`（0x803）；
  2. 删除 `Kernel → Add` 中 disabled 的 `AMFIPass.kext`、`AirportMtkBtPatcher.kext`、`AirportMtkBtFw.kext` 条目；
  3. 从 `/Volumes/ESP/EFI/OC/Kexts/` 移出上述 3 个 kext 与所有 `._*` AppleDouble 文件到 `~/gpu/archive/esp-kexts-20261225-175302/`；
  4. 保持 `NMTrust`（紧跟 Lilu）、`PhxBringup`、`SMCPhxSensor`、`AirportMtkWlan` 及其顺序；`DeviceProperties` 当时为空（后续 15bf 适配见第 4 节）；
  5. `boot-args` 保持实际已清理的无 AMFI bypass 值；`SecureBootModel=Disabled`；保留 `NVRAM → Delete`；
  6. 将 `/Volumes/ESP/EFI/OC/` 中历史个人配置备份（`config.plist.backup-*`、`config.plist.pre-*`）移到 `~/gpu/archive/esp-oc-backup-configs-20261225-175302/`。
- **验证**：修改前、写入临时文件后、替换后均经 OpenCore 1.0.8 `ocvalidate`（`No issues found`）与 `plutil -lint` 通过；修改后的脱敏审计见 `~/gpu/state/efi-config-audit-after.json`。
- **生效**：需重启后由 OpenCore 的 `NVRAM → Delete/Add` 将 `csr-active-config` 写入 0x803；重启前 `nvram csr-active-config` 仍是旧值。

## 4. 当前待执行（root/sudo）与已完成项

已完成（2026-12-25）：`~/gpu/staging/` 已同步到 `/Users/Shared/phx-v2`（旧目录备份 `/Users/Shared/phx-v2.backup-20261225-180142`）；`local.nullarc.conf` 的 `ZEROCOPY_ENABLE`、`HWCURSOR_ENABLE`、`POWER_TUNE_ENABLE`、`VCN_ENABLE` 已置 0，18:09 重启日志确认 phase 2/3/4 disabled 并 `completed`；`nvram csr-active-config` 已为 `03080000`；`doctor` 为 HEALTHY（9 PASS / 3 WARN / 0 FAIL，WARN 来自无 sudo 的 seal 检查、VCN 未启用与 fault sysctl）。`/Library/Application Support/Nullarc/` 仍只有 orchestrator；需要 phase 2–4 时再安装 `phx-zerocopy.sh`、`phx-power-tune.sh`、`phx-vcn.sh`、`phx-vcnstage`、`vcn_4_0_2.bin` 与 `/Library/Video/Plug-Ins/PhxVcnVideoDecoder.bundle` 后把对应 ENABLE 改回 1。

已完成（2026-12-25）：15bf 兼容版 `NVMTLDriver` 已安装（CDHash `dc2e7535b29dae3c6535857c98d2c3f71592e335`，swap 备份 `~/gpu/backups/swap-15bf-20261225-182426`）。Metal 3D 已验证：默认设备 `AMD Phoenix captured profile (RADV PHOENIX)`、`all=1`，compute 与离屏三角形渲染读回均正确。

当前 2D 桌面为软件/固件回退：`debug.nmxaccel_headless=1` 时 `WindowServer` 被 NVMTL 拒绝（日志 `headless GPU: no device for WindowServer`），显示走 `IONDRVFramebuffer`。曾因 allow-list 顺序为 `*` / `!WindowServer`（首匹配使 `!WindowServer` 失效），WindowServer 启动早期（headless 仍为 0）拿到 NVMTL 设备，于 18:29:16 在 CoreAnimation `CA::OGL::Context::push_surface` 触发 SIGABRT（崩溃报告 `WindowServer-2026-12-25-182931.ips`），重登后留下白屏/software 回退。2026-12-25 18:45 已将 `/Library/GPUBundles/nvmtl-allow.txt` 改为 `!WindowServer` 在前、`*` 在后（备份 `~/gpu/config/nvmtl-allow.txt.bak.20261225-184448`），等待重启验证。

待执行：重启验证不再登录闪退/白屏；2D 保持固件 framebuffer 稳定（非加速），3D 仍 `all=1`。若需要 **2D 桌面 GPU 加速**，需单独实现 M2/PhxAMDFB 的 WindowServer 接管；当前 v2 固件启动路径不提供。

## 5. 回滚

- ESP 配置/kext：从 `~/gpu/backups/pre-clean-20261225-175302/ESP/EFI/` 复制回 `/Volumes/ESP/EFI/` 对应位置。
- `~/gpu` 旧目录：`~/gpu/archive/20261225-175302/` 保留原 `nullarc-0.13.0/`、`startup-local/`、旧 `tools` 符号链接、手工兼容包与 source tarball。
