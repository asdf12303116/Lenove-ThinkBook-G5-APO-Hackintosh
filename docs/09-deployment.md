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
| nullarc kexts | `NMTrust`（紧跟 Lilu）、`PhxBringup`（MinKernel 25.0.0）、`SMCPhxSensor`、`PhxCPPC`（1.0.4，MinKernel 25.0.0） | 无 |
| Wi-Fi | `AirportMtkWlan.kext` 启用 | 无 |
| 蓝牙 MTK | `AirportMtkBtPatcher`/`AirportMtkBtFw` 已从配置与 Kexts 移除 | 无 |
| boot-args | `revpatch=cpuname,sbvmm ipc_control_port_options=0 bt_pcie_srs=1 bt-transport-override=0 phx780m=1 phx_uma_vram=2 phxfbhires phxfbhidpitrial=1 wujiexhci=1` | Recovery 旧参数 |
| DeviceProperties | `PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x0) → IODisplayEDID`（128 字节 EDID；不使用 device-id 伪装） | 空 |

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

## 6. 2026-12-25 20:20 更新：M2/零拷贝、EDID 路径与 VCN

- **显示与 3D 已实机验证**：15bf 兼容版 NVMTLDriver 正常，Metal `all=1`；`PhxAMDFB` M2 桌面接管 2560×1600 @ 120 Hz，`phxfb-boot=1` 已由 rearm 自动续期；`debug.phxfb_zerocopy=1`、`phxfb_zc_async=1`、`zc_flips=1749`、`zc_faults=0`，`phxfb_hwcursor=1`、`hwcur_errors=0`，DRR `debug.phxfb_drr=1`，`PhxFBHiResModeFlag=Yes`；WindowServer PID 197 稳定，无新崩溃。
- **EDID 物理尺寸未生效的根因与修正**：本机 ACPI `PCI0._UID = 1`（DSDT `Name (_UID, One)`），macOS `AppleACPIPlatformExpert` 构造 canonical path 时按 `_UID` 匹配，而此前 `DeviceProperties` 使用 `PciRoot(0x0)`，所以 OpenCore `/efi/device-properties` 里虽有 EDID blob，`VGA@0`/`PhxAMDFB` 都读不到。2026-12-25 20:16 已将 `src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist` 与 `/Volumes/ESP/EFI/OC/config.plist` 的 key 改为 `PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x0)`；四份均经 `plutil -lint` 与 OpenCore 1.0.8 `ocvalidate`（`No issues found`），ESP 除该 key 外与改前一致（SMBIOS 字段未变）。备份：`~/gpu/backups/pre-edid-root1-20261225-201639/`（ESP 改前）与 `pre-edid-root1-20261225-201651/`（脱敏配置）；**待重启验证** `PhxFBPanelWidthMm=344`、`PhxFBPanelHeightMm=215`、`CGDisplayScreenSize≈344×215 mm` 及真实 ID override `e6f:1615` 生效。
- **VCN 4.0.2 已启用并加载固件**：从官方 v0.13.0 tarball 安装 `/Library/Application Support/Nullarc/phx-vcn.sh`（SHA256 `98a229c4…`），从 `~/gpu/staging/gpu/fw/vcn_4_0_2.bin` 安装固件（SHA256 `5633a521…`）；本机缺少 owner-supplied 的 `phx-vcnstage`，按其 selector 125 ABI 在 `~/gpu/build/vcnstage/phx-vcnstage.cpp` 构建了本地 staging 工具（安装为 `/Library/Application Support/Nullarc/phx-vcnstage`，SHA256 `54977711…`）。`local.nullarc.conf` 与 `~/gpu/config/local.nullarc.conf` 的 `VCN_ENABLE=1`、`VCN_ARENA_SOURCE=1`、`VCN_GPUVM_ENABLE=0`；手动运行 `phx-vcn.sh` 结果 `stage rc=0`、`status=0x00000000 fw_addr=0x8008a10000`、`VCN OK: gate=1 fw_loaded=Yes arena_source=1 gpuvm=0 backing=uma-wb-chunk pool=134217728`；`doctor` 的 `vcn_fw` 为 PASS；备份 `~/gpu/backups/pre-vcn-20261225-202040/`。VT 查询：Metal 初始化后 `avc1/avc3/hvc1/hev1/av01=True`、`vp09=False`；冷进程 `avc1=False`（`/Library/Video/Plug-Ins/PhxVcnVideoDecoder.bundle` 尚未安装，冷启动插件/信任链与 `NMTrustList`/AuxKC 更新留待后续）。`debug.phx_vcn_decodes/encodes` 在真实播放前为 0；`debug.phx_vcn_errors/resets=0`、`phx_hang_kills=0`、`phx_uma_vram_faults=0`、`phxfb_zc_faults=0`。
- **尚未启用/未验证**：`POWER_TUNE_ENABLE=0`（无 `phx-power-tune.sh`/daemon，`PhxCPPC` 未加载）；`PHX_SDMA_UNHALT=0`/`PHX_GFXOFF=0`；`debug.phxfb_10bit=0`；睡眠/唤醒/S4 未验证。`sudo nullarc-ctl doctor` 当前 `PASS=11 WARN=0 FAIL=1`，唯一 FAIL 是既有的 `boot_args_seal`（startup-config.m2/trial 缺 `sealed_contract.boot_args_sha256`），与本次 VCN/EDID 修改无关。

## 7. 2026-12-25 21:15 更新：软件光标、Power-tune/PhxCPPC 与 VCN GPUVM

- **软件光标临时方案**：`1440×900@120` 缩放模式的硬件光标仍存在 slot-VA 白框 bug，本次不修 `PhxAccel`；已设 `debug.phxfb_hwcursor=0`、创建 `/Users/Shared/gpu/phxhwcursor-off`，并将两份 `local.nullarc.conf` 的 `HWCURSOR_ENABLE` 设为 0。当前桌面使用软件光标，白框消失；硬件光标修复留待后续。
- **PhxCPPC 1.0.4**：用 `~/gpu/MacKernelSDK` 构建，CDHash `f8c69f6e14528ee41490c69eaa131a7cb4c937de`，已安装到仓库 `EFI/OC/Kexts/PhxCPPC.kext`、ESP `/Volumes/ESP/EFI/OC/Kexts/PhxCPPC.kext`，并加入四份 daily 配置的 `Kernel → Add`（紧跟 `SMCPhxSensor.kext`，MinKernel 25.0.0）；`plutil -lint`、`ocvalidate` 通过，ESP SMBIOS 未变。`tools/build_efi.py` 的仓库固定 kext 列表已加入 `PhxCPPC.kext`。
- **power-tune 资产**：安装 `/Library/Application Support/Nullarc/phx-power-tune.sh`（SHA256 `5ef7690f…`）与 `/Library/Preferences/local.nullarc.phx-power-tune.conf`，配置 `PM_CG=1`、`PM_MODE=1`、`CPPC_ENABLE=1`、`CPPC_MAX=160`、`CPPC_EPP=160`、`PHX_SDMA_UNHALT=0`、`PHX_GFXOFF=0`、`PMF_WATCH=1`、`PMF_WATCH_WRITE=0`、`DYTC_BOOT_MODE=keep`；`local.nullarc.conf` 与 `~/gpu/config/local.nullarc.conf` 设 `POWER_TUNE_ENABLE=1`，由统一 `local.nullarc.boot` phase 2 执行（不额外安装旧 LaunchDaemon）。dry-run 显示将写入 `phx_pm_cg=1`、`phx_pm_mode=1`、`phx_cppc_max=160`、`phx_cppc_epp=160`；**待重启验证**。
- **VCN 动态 GPUVM**：两份 `local.nullarc.conf` 设 `VCN_GPUVM_ENABLE=1`；**待重启验证** `debug.phx_vcn_gpuvm=1`、`phx-vcn-gpuvm=Yes`、`phx-vcn-gpuvm-faults=0` 及 VCN probe。
- **保持不启用**：10-bit SDR（`debug.phxfb_10bit=0`，不设 `phxfb-10bit`）、GFXOFF（`PHX_GFXOFF=0`）、SDMA0 unhalt（`PHX_SDMA_UNHALT=0`）、睡眠/S4。备份：`~/gpu/backups/pre-powertune-vcngpuvm-20261225-211417/`（ESP 配置/kext、AuxKC、power-tune/Nullarc 配置）；`~/gpu/build/phxcppc/PhxCPPC.kext` 为构建产物。

## 8. 2026-12-25 21:26 电池与 SimpleHDA 声卡准备

- **电池**：从 VirtualSMC 1.3.8 取 `SMCBatteryManager.kext`，并固定 `ECEnabler.kext` 1.0.6（`versions.lock.json` 新增 `simplehda`/`ecenabler` 并已通过 `fetch_deps.py` 校验；`tools/build_efi.py` 保留列表加入 `SimpleHDA.kext`、`SMCBatteryManager.kext`、`ECEnabler.kext`）。三份/四份 daily 配置的 `Kernel → Add` 顺序为 `Lilu → NMTrust → SimpleHDA → PhxBringup → VirtualSMC → SMCBatteryManager → ECEnabler → SMCPhxSensor → PhxCPPC`。
- **声卡**：`SimpleHDA.kext` 1.0.3（`SimpleHDA-Tahoe-v1.0.3-RELEASE.zip` SHA256 `b7876d9d…`）安装到仓库与 ESP，`Kernel → Quirks → DisableLinkeditJettison` 已为 true，Lilu 1.7.2 满足 ≥1.7.1；AZAL 路径 `PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x6)` 注入 `layout-id=11`（ALC257 Lenovo 首选），未安装外置 AppleALC/VoodooHDA；失败时依次试 18/86/96/97/99/100/101，最后用 `-shdavd` 通用后端；HAL 包可选。ESP SMBIOS 未变；`plutil -lint` + `ocvalidate` 通过。备份：`~/gpu/backups/pre-battery-simplehda-20261225-212557/`。
- **待重启验证**：`AppleSmartBattery`/电池百分比、`SimpleHDABackend`/`SimpleHDAState`、`AppleHDA` 恢复、扬声器/耳机/麦克风；同时确认上节尚未重启验证的 `PhxCPPC`/power-tune/VCN GPUVM。

## 9. 2026-12-25 21:57 Dock「App」总入口走 CPU

- **现象与根因**：Dock 最左的「App」是 macOS 26 `Apps.app`（`com.apple.apps.launcher`，`LSUIElement` Docklet），点击后 Dock 调起 `Spotlight.app` 的 App Library。Spotlight 预热 Vision/CoreSceneUnderstanding 时请求 `MPSNeuralNetwork.framework/Resources/default.metallib`；NVMTL 因神经网络内核风险默认拒绝，`MPSDevice::GetLibrary` 调 `MTLReportFailure` 触发 Spotlight `SIGABRT`，Dock 客户端消失，面板不出现。`mediaanalysisd`/`photoanalysisd` 也有同类崩溃。
- **处理**：沿用旧 `phxboot.sh` 的 CPU 回退思路，把 `/Library/GPUBundles/nvmtl-allow.txt` 改为：

  ```text
  !WindowServer
  -Spotlight
  -mediaanalysisd
  -photoanalysisd
  *
  ```

  即按首个匹配规则拒绝这些进程获取 NVMTL Metal 设备，让 Spotlight/Vision/MPS 与后台分析进程走 CPU；普通 App 仍匹配 `*` 使用 Metal。同步到 `~/gpu/config/nvmtl-allow.txt`。未修改 `NVMTL_ALLOW_NN`，未重签或重建 Trust/AuxKC。备份：`~/gpu/backups/pre-spotlight-cpu-20261225-215717/`。
- **验证**：终止旧 `Spotlight`/`mediaanalysisd`/`photoanalysisd` 后，`open -b com.apple.apps.launcher` 触发 App Library，`Spotlight` 进程保持运行，窗口 `layer=23 bounds=844x577` 出现在屏上；无新 Spotlight `.ips`，日志无 `MPSNeuralNetwork` 拒绝或 `MTLReportFailure`；WindowServer PID 197 未变，`debug.phxfb_zerocopy=1`、`zc_faults=0`、`debug.phxfb_drr=1`、`debug.phxfb_hwcursor=0` 均正常。

## 10. 2026-12-25 22:31 Wujie USB 修复写入 ESP

- 仓库提交 `fcc28ae` 已包含 `WujieXhciIntx.kext`（x86_64，`MinKernel 25.0.0`、`MaxKernel 25.99.99`，`codesign --verify --deep --strict` 通过）及 daily `boot-args` 末尾 `wujiexhci=1`；Recovery 模板不变。
- 已将 `EFI/OC/Kexts/WujieXhciIntx.kext` 复制到 `/Volumes/ESP/EFI/OC/Kexts/`，并在 ESP `config.plist` 的 `Kernel → Add` 末尾加入 Wujie 条目、`boot-args` 追加 `wujiexhci=1`；仅这两处变化，ESP `PlatformInfo`（真实 SMBIOS/ROM）保持不变。同步 `~/gpu/config/config.daily.plist`。`plutil -lint` 与 `ocvalidate` 均通过。备份整个 ESP：`~/gpu/backups/pre-wujie-20261225-223143/ESP/`。
- **待重启验证**：约 45 秒后查 `WujieXhciIntx loaded (boot-arg 1)` / `mode 1 on 4 controllers`、`debug.wujiexhci=1`、`debug.wujiexhci_storms=0`，再验证 C 口 10Gbps UAS、A 口 USB 2.0 BOT、ADB 与摄像头。回退：`sysctl -w debug.wujiexhci=0`，或从备份恢复 ESP config/Kexts 后重启。

## 11. 2026-12-25 22:49 M2 启动黑屏恢复与防复发

- **现象**：2026-12-25 22:34 重启后读完苹果进度条黑屏；`pmset` 显示开机后无 Sleep/Wake（`willsleep=0`），不是唤醒问题。`PhxAMDFB`/`display0`/背光正常，但 `WindowServer` 在 `phx_v2_startup` 完成 M2 arming 前约 2 秒创建了离线虚拟主显示（`setup_virtual_framebuffers` / `Setting offline display 0x00000000 main`），之后反复 `Invalid display 0x5b81c5c0`；`CGGetOnlineDisplayList` 为 0。
- **手动恢复**：执行 `sudo launchctl kickstart -k system/com.apple.WindowServer` 后 WindowServer 重新枚举 PhxAMDFB，`online_count=1`、`1440x900 @120Hz`、WindowServer PID 2738、`debug.phxfb_zc_faults=0`。
- **防复发修改**：
  1. `/Library/Application Support/Nullarc/phx-m2-rearm.sh`：增加 `online_displays()`（CoreGraphics `CGGetOnlineDisplayList`）与 `debug.phxfb_zc_flips` 非零校验；稳定窗口内在线显示数为 0 或 `zc_flips<=0` 时不提交 `phxfb-boot=1`。同步 `~/gpu/tools/launchd/phx-m2-rearm.sh` 与 nullarc `tools/launchd/phx-m2-rearm.sh`。
  2. `/Library/Application Support/Nullarc/nullarc-boot-orchestrator.sh`：phase 1 后新增 phase 1b；若 v2 启动后在线显示数为 0 且 WindowServer 存在，自动 `launchctl kickstart -k system/com.apple.WindowServer`，等待最多 20 秒；仍失败且 PhxAMDFB 存在时清除 `phxfb-boot` 避免下次重复黑屏。副本保存于 `~/gpu/deploy/nullarc-boot-orchestrator.sh`。
- **验证**：`bash -n` 通过；root JXA `CGGetOnlineDisplayList` 返回 1；改后 `phx-m2-rearm.sh` 以 `PHX_REARM_DRY_RUN=1` 试运行通过（`online=1 zc_flips=1`，仅输出 DRY_RUN 未写 NVRAM）。备份：`~/gpu/backups/pre-display-recovery-20261225-224858/`。**待下次重启验证**自动恢复链路与 rearm 守卫。
- **22:52 首次重启验证与误判修正**：重启后 `online_count=1`、`1440x900 @ 120Hz`，orchestrator 记录 `display: online displays=1`；但静止桌面在 15 秒稳定窗口内 `zc_flips=0`，rearm 误判 `zc_flips=0->0` 跳过续期，导致 `nvram phxfb-boot` 未设置。22:55 已修正 `phx-m2-rearm.sh`：以 `online>=1` 为硬条件，`zc_flips` 仅记录不再作为失败条件；live/`~/gpu/tools/launchd`/nullarc 三处同步，备份 `~/gpu/backups/pre-rearm-online-only-20261225-225532/`。已在本机以 root 实际运行 rearm：`M2 REARM OK: phxfb-boot=1 committed (... zc_flips=0 online=1)`，确认 `nvram phxfb-boot=1`。待下次重启复核。
- **23:20 去掉 -v 后黑屏复现与日志判据修正**：去掉 `-v keepsyms=1 debug=0x100` 后启动时序变化，23:20:16 WindowServer 在 M2 arming（23:20:18）前创建 offline 显示，`online=0`；但在 23:20:18/23:20:58 瞬间 `CGGetOnlineDisplayList` 返回 1，导致 phase 1b 与 rearm 均误判通过。手动 kickstart 后登录恢复 `online=1`。23:29 已加固：`online_displays()` 额外要求 `main!=0` 且 `asleep==0`；orchestrator 与 rearm 新增 `ws_offline_log()`，检查当前 WindowServer PID 自本次启动以来是否记录 `Setting offline display`；命中时 orchestrator 自动 kickstart 并验证新 WindowServer 无 offline 日志且在线，失败则清 `phxfb-boot`；rearm 命中 offline 日志则不续期。备份 `~/gpu/backups/pre-ws-logguard-20261225-232942/`；live/`~/gpu/tools/launchd`/nullarc/`~/gpu/deploy` 已同步。干跑当前 session（WindowServer PID 2033 有历史 offline 日志）确认 rearm 跳过续期。待重启验证。
