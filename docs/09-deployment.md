# 目标机部署目录与清理记录

本文件记录 **Lenovo ThinkBook 16 G5+ APO（Ryzen 7 7840H / Radeon 780M `1002:15bf`）** 的 OpenCore EFI 与 NullArc 部署目录、启动验收和回退步骤。

**2026-12-26 实测配置**　M2 通过 PhxAMDFB 接管内屏，WindowServer 使用 Metal 合成。桌面为 1440×900 HiDPI，渲染尺寸 2880×1800，面板输出 2560×1600、120 Hz。当前保留 `/Users/Shared/gpu/phxdrr-off`，跳过登录时追加 60 Hz 模式的步骤。首次对照启动中亮度和应用窗口正常，自动续期成功。[亮度对照与恢复 60 Hz 的步骤](#登录后背光变暗与桌面空间异常的对照)

**2026-12-26 NullArc 部署整合**　系统侧安装脚本已整合为项目内 `tools/deploy.py`，实际运行目录为 `~/gpu`：`~/gpu/deploy/deploy.py`、`~/gpu/payload/`、最新 `nullarc-ctl`（`~/gpu/tools/nullarc/`）、`~/gpu/backups/` 和 `~/gpu/state/`。ESP/OpenCore EFI 不在该工具管理范围。旧 `~/gpu`（含旧 deploy 脚本、固定 v0.13 `nullarc-ctl`、`build/`、`staging/`、`release/`、`archive/`、`backups/`）完整归档到 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`。

- `NVMTLDriver.bundle` 已纳入当前仓库构建：`python3 tools/build_kexts.py --with-nvmtl` 使用子模块 `src/kexts/nullarc`（`fix/display-hidpi-backlight-wake`，tip `163b9723`，含 NVMTL profile 匹配提交与 SMCPhxSensor 1.3.0 ITE 风扇回退）、锁定的 `vulkan_headers`（commit `b32b336a…`）和 `nullarc_release_v0130`（SHA256 `2edd2c41…`）组装 `build/nvmtl/NVMTLDriver.bundle` 与 `build/nvmtl/manifest.json`。本次构建主二进制 SHA256 `ebe1db59886c0ca1e9d559268c55b0afb735a2afd693eacf661d490fdba22c16`、CDHash `46bbdbba37235d00665883aea7ed6e143d4fb226`；live 已应用为 `ebe1db59…`（原 15bf `3c302076…` 已备份），待重启验证 Metal。
- `SMCPhxSensor.kext` 已构建为 1.3.0（SHA256 `767824b970653e712204f376be0e8aaf73450d612d1b189244464a65718cb3f2`）：先在 G6+ AHP 的 `\_SB.GZFD.WMAE` 上尝试，失败后在 21J2 上校验 ITE IT5571 芯片 ID `0x5571` 并只读 XRAM `0x181E..0x1821`，`RPM = 2156250 / count`，count `0`/`0xFFFF` 视为 0 RPM，5 次高字节复读去抖；仅通过 SIO `0x4E/0x4F` 选择地址，无 EC/PWM 写入。已同步到内置 ESP 的 `EFI/OC/Kexts/SMCPhxSensor.kext`，待重启实机验证。
- 统一工具仅管理 `runtime`、`startup`、`config`、`phxaccel`、`nvmtl` 与 M2 `trial/accept`；`apply`/`rollback` 必须显式 `--apply` 且需要 root，修改前全量预检，失败自动回滚。`phx-vcnstage` 比较时忽略 `LC_UUID`（已用 LLVM 确认 live 与 build 只有 16 字节 UUID 差异）；`nvmtl` 使用最新版 `nullarc-ctl swap --allow-unlisted-cdhash` + `trust-sync --extra-binary <VCN 插件>`，保留 9 个唯一 CDHash，不运行官方 v0.14 全量安装器。`check` 同时核对 bundle 内非主程序文件、PhxAccel 的 AuxKC UUID 与路径、NMTrustList 中的 NVMTL 与 VCN 插件 CDHash；`copyright.txt` 仅留在 `build/firmware/`，不进入 payload 或检查项。
- 清理检查结果（非 root）：`runtime` 7 项 OK（含 `phx-vcnstage` UUID 等价）、`config` 5 项 OK、`phxaccel` 3 项 OK（主程序 + 2 个 bundle 文件 + AuxKC）、`nvmtl` 3 项 OK（主程序 + 10 个 bundle 文件 + 信任链 11 hashes）；`startup` 已降为 15 项目录 root-only，非 root 显示 `UNKNOWN`，需 `sudo ~/gpu/deploy/deploy.py check`。旧用户态亮度代理 `local.nullarc.brightness` 已停止并移出，备份在 `~/gpu/backups/pre-brightness-agent-20261226-232344/`；内置 `PhxAccel` 的 `phxfb-brightness` 负责跨重启亮度恢复。
- 本次未触碰 ESP 配置、kext 或 `/System` 下现有文件；live `PhxAccel`、runtime、startup 配置均未改变。

### 瞬态 GPU/M2 故障的自动恢复（2026-12-27）

一次 GB7 OpenCL 触发的 GPU hang 暴露了旧逻辑过度持久化的问题：`phx-zerocopy.sh` watchdog 写入的 `phxzc-off` 会跨重启一直关闭 zero-copy，`m2_fail()` 也会直接删除 `phxboot-m2`，导致重启后停在固件桌面且必须手动清理标记和重写 NVRAM。

新逻辑保留当前启动内的立即保护，同时让干净重启自动恢复一次：

- **zero-copy**：首次 watchdog/guard/readback 故障仍立即关闭 zero-copy 并写 `phxzc-off`，同时写配对标记 `/Users/Shared/gpu/phxzc-auto`。下一次启动的 `nullarc-boot-orchestrator.sh` 在 phase 1 前自动清除这个瞬态 `phxzc-off`，让本次启动重新尝试 zero-copy；连续稳定运行 60 秒后 `phx-zerocopy.sh` 清除 `phxzc-auto`。若重试启动再次故障，则删除 `phxzc-auto` 并保留 `phxzc-off`，升级为持久停用。手动创建的 `phxzc-off`（无 `phxzc-auto`）仍永久有效。
- **M2**：`m2_fail()` 首次失败不再删除 `phxboot-m2`，而是写 `/Users/Shared/gpu/phxboot-m2.retry`，清除 `phxfb-boot` 后回退固件桌面。固件桌面启动完成后，orchestrator 自动为该标记写一次 `phxfb-boot=1` + `IONVRAM-FORCESYNCNOW-PROPERTY=phxfb`，下一次重启即自动重试 M2。重试成功后 `phx-m2-rearm.sh` 在 `M2 REARM OK` 后清除 `phxboot-m2.retry`；若重试再次失败，则删除 `phxboot-m2` 和 retry 标记并真正 disarm，避免循环。
- 当前 live 已手动恢复为 M2 + zero-copy 正常运行，以上新脚本需要执行 `python3 tools/deploy.py stage` 后通过 `sudo ~/gpu/deploy/deploy.py apply runtime --apply` 安装，下一次重启生效。

## 1. 目录映射

| 资产 | 仓库/源 | 目标机位置 | 说明 |
| --- | --- | --- | --- |
| 日常 OpenCore 配置源 | `src/oc/config.plist` | — | 脱敏 daily profile |
| 日常 OpenCore 组装结果 | `templates/EFI` + 依赖 + `src/` → `build_efi.py` → `build/EFI` | `/Volumes/ESP/EFI/`（由 `personalize.py` 注入本机 SMBIOS） | 个人 SMBIOS 只在 `build/EFI` 与 ESP；`templates/EFI` 仅静态骨架 |
| Recovery OpenCore 配置源 | `src/oc/config.recovery.plist` | — | Recovery/Ventoy profile |
| Recovery 个人 EFI | `personalize.py --profile recovery` → `build/EFI-recovery` | Ventoy 的 `OpenCore-EFI.img` | `make_ventoy_img.py --profile recovery`（默认） |
| ACPI 源/产物 | `src/acpi/*.dsl` → `build/EFI/OC/ACPI/*.aml` | `/Volumes/ESP/EFI/OC/ACPI/` | 三张 SSDT |
| 上游 EFI Kexts | `.cache/deps/{lilu,virtualsmc,forgedinvariant,restrictevents,voodoops2,voodooi2c,rtl8111,simplehda,ecenabler,brightnesskeys,airportmtkwlan,applemcereporterdisabler}` | `build/EFI/OC/Kexts/` → ESP | `fetch_deps.py` 下载并校验 |
| 本地 kext | `src/kexts/WujieXhciIntx` 与 `src/kexts/nullarc` submodule → `build_kexts.py` → `build/kexts` | `build/EFI/OC/Kexts/` | 本地编译；不放在模板目录 |
| 本地工具与运行时 | `src/tools/phx-vcnstage`、`src/startup`、nullarc submodule `tools/` → `build_efi.py`/`build_kexts.py` | `build/bin/`、`build/runtime/`、`~/gpu/payload/` | 生成物可重建；`tools/deploy.py stage` 准备实际部署副本 |
| NVMTLDriver.bundle | 子模块 `src/nmplugin` + `vulkan_headers` + `nullarc_release_v0130` → `build_kexts.py --with-nvmtl` | `build/nvmtl/NVMTLDriver.bundle`、`~/gpu/payload/nvmtl/` | 15bf profile 匹配本地编译版；主二进制 `ebe1db59…`、CDHash `46bbdbba…`（live 仍为旧 `3c302076…`） |
| NullArc 部署管理器 | `tools/deploy.py`、`src/deploy/*` | `~/gpu/deploy/deploy.py`、`~/gpu/payload/`、`~/gpu/tools/nullarc/`、`~/gpu/backups/`、`~/gpu/state/` | 统一 stage/check/apply/rollback/m2；ESP/EFI 不在此范围 |
| 个人化构建产物 | `build/EFI`、`build/EFI-recovery`、`build/SMBIOS*.txt` | — | 已被 `.gitignore` 忽略，不提交 |
| nullarc 源码 | `src/kexts/nullarc`（`asdf12303116/nullarc` 的 `fix/display-hidpi-backlight-wake`） | — | git submodule；基于 release `v0.14.0`，tip `163b9723` |
| nullarc 运维工具 | 最新版：子模块 `tools/nullarc-ctl`、`tools/nullarc_ctl/`、`tools/security/`、`src/nmtrust/` | `~/gpu/tools/nullarc/` | 由 `tools/deploy.py stage` 从子模块安装，保持相对目录结构；不再使用旧固定 v0.13 副本 |
| 官方发布物 | `.cache/deps/nullarc_release_v0130`（`versions.lock.json` 锁定） | 仅作为 `build/nvmtl` 伴生资源来源 | 官方 `nullarc-v0.13.0-macos26-x86_64.tar.gz`（SHA256 `2edd2c41…`）；不运行官方安装器 |
| 运行时部署快照 | `tools/deploy.py stage` → `~/gpu/payload/`（`build/runtime`、`build/nvmtl`、`build/kexts`、`build/bin`、`build/firmware`、`src/deploy`） | `~/gpu/payload/` → 系统目标（由 deploy.py apply） | 旧 `~/gpu/staging/` 已归档，不再作为来源 |
| 固件 | `.cache/deps/amdgpu_firmware`（Debian `firmware-amd-graphics`）→ `build/firmware/` | `~/gpu/payload/startup/fw/` 与 `payload/runtime/vcn_4_0_2.bin` → `/Users/Shared/phx-v2/gpu/fw/`、`/Library/Application Support/Nullarc/` | 9 个启动固件 + `vcn_4_0_2.bin`；`copyright.txt` 仅保留于 `build/firmware/`，不部署、不检查 |
| 配置模板 | `src/deploy/launchd/`、`src/deploy/preferences/`、`src/deploy/gpubundles/` | `~/gpu/payload/config/` → `/Library/LaunchDaemons`、`/Library/Preferences`、`/Library/GPUBundles` | `tools/deploy.py stage` 复制到 payload；当前 live 与模板一致 |
| 备份 | `tools/deploy.py apply` | `~/gpu/backups/deploy-YYYYMMDD-HHMMSS/` | 含 `manifest.json` 与修改前文件；支持 `rollback --apply`；历史备份在归档目录 |
| 状态记录 | `tools/deploy.py stage` | `~/gpu/state/staged.json` | 记录 staging 时间、repo/submodule commit、payload manifest SHA256 |
| 历史 `~/gpu` 归档 | 2026-12-26 清理 | `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/` | 旧 deploy 脚本、`tools/`、`build/`、`staging/`、`release/`、`archive/`、`backups/`、旧 `state/`/`config/` 完整保留 |
| 本地实验数据 | — | `~/project/artifacts/hackintosh/` | 从仓库移出的 `bootlog/`、`hwinfo-other/`、`livecd-results/`、`fn-drv/` |
| 系统驱动 | 官方 release 的 `PhxGPU`、`Library/Extensions`（部分本地修改） | `/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU`、`/Library/GPUBundles`、`/Library/Extensions`、`/Library/KernelCollections/AuxiliaryKernelExtensions.kc` | 系统固定路径；来源差异见下节 |
| 后台服务 | — | `/Library/LaunchDaemons/local.nullarc.boot.plist`、`/Library/Application Support/Nullarc/nullarc-boot-orchestrator.sh`、`/Library/Preferences/local.nullarc.conf` | 仅 orchestrator 已安装，phase 资产见第 4 节 |

### 1.1 仓库整理与已安装文件来源（2026-12-26）

- 根目录 `EFI/` 已迁移为 `templates/EFI/` 静态骨架；`config.plist`、`OC/ACPI`、`OC/Kexts` 不再提交在模板中，由 `build_efi.py` 生成到 `build/EFI`。
- `src/kexts/nullarc/` 为 `https://github.com/asdf12303116/nullarc.git` 的 git submodule，固定在 `fix/display-hidpi-backlight-wake` 分支（当前 tip `163b9723`：在 `v0.14.0` / `7de0bfaf` 基础上含 7 个本地提交；原 5 个显示/启动提交后追加 `fix(nmplugin): match NVMTL devices by supported GPU profile` 与 `fix(smcphx): read fan RPM from ITE IT5571 tachometer on 21J2`；历史压缩 tip 曾为 `f71f8238`）。四个 EFI 本地 kext（`NMTrust`、`PhxBringup`、`PhxCPPC`、`SMCPhxSensor`）由 `build_kexts.py` 调用子模块源码本地编译；`WujieXhciIntx` 由 `src/kexts/WujieXhciIntx` 编译。上游同步只跟踪正式 release tag（当前 `v0.14.0` / `7de0bfaf`），main 中间提交暂不处理。同步后 `build/runtime/Nullarc/nullarc-boot-orchestrator.sh`、`phx_v2_startup.py`、`phx-m2-rearm.sh` 与 live 已安装版本字节一致（SHA256 `117bfbac…`、`9c4c3f61…`、`99288493…`），`PhxAccel` 候选 SHA256 仍为 `fa73783f…`；未运行 v0.14.0 安装器，未改动 live 系统。v0.14.0 installer 的 trust plan 仅覆盖 staged `PhxGPU`，不含 `Library/Video/Plug-Ins` 的 VCN 插件路径；统一部署工具调用最新版 `nullarc-ctl trust-sync` 时显式追加 `--extra-binary /Library/GPUBundles/nvmtl/PhxVcnVideoDecoder.bundle/Contents/MacOS/PhxVcnVideoDecoder`，保留 `NMTrustList` 9 个唯一 CDHash（含 VCN 插件 CDHash `ed3251db…`）。
- 依赖统一由 `versions.lock.json` 与 `fetch_deps.py` 管理：除已有 OpenCore/kext/espack/OcBinaryData 外，新增 `mackernelsdk`（固定 commit `3f750085caa17ec3a7880f11c11bf4f48cd6a164`）、`lilu_debug` 1.7.2、`virtualsmc_debug` 1.3.8、`amdgpu_firmware`（Debian `firmware-amd-graphics 20261124-1`）、`airportmtkwlan` 2.4.7、`applemcereporterdisabler` 1.2、`vulkan_headers`（commit `b32b336a4e540ca06c830c48deee337b6f5bca20`）与 `nullarc_release_v0130`（官方 v0.13.0 tarball，SHA256 `2edd2c41…`，`fetch_deps.py` 支持 `type: "tar"`）。`AirportMtkWlan` 与 `AppleMCEReporterDisabler` 不再作为本地文件跟踪；此前 WiFi 由 pkg/本地副本安装，仓库构建统一改用上游锁定资产。本地编译所需 DEBUG SDK 不再依赖 `/tmp` 临时下载；`vulkan_headers`、`nullarc_release_v0130` 统一进入 `.cache/deps/`，不再放 `~/gpu`。
- 本地专属源码：`src/tools/phx-vcnstage/phx-vcnstage.cpp`（selector-125 实现，编译到 `build/bin/phx-vcnstage`）；`src/startup/` 保存 `startup-config.{m2,trial}.json`、`pm-gate.conf` 及对子模块 `tools/phx_v2_startup.py` 的本机几何/控制台补丁（应用后复制到 `build/runtime/startup/`）；`src/deploy/` 保存部署配置模板和 `~/gpu/README.md` 模板。
- `NVMTLDriver.bundle` 主二进制由 `build_kexts.py --with-nvmtl` 使用子模块 `src/nmplugin`、`vulkan_headers` 与 `nullarc_release_v0130` 的伴生库/Info.plist/air-runtime 重编并签名到 `build/nvmtl/NVMTLDriver.bundle`；`build/nvmtl/manifest.json` 记录 executable SHA256、CDHash、源提交及全部文件 hash。`~/gpu/payload/nvmtl/` 是 `tools/deploy.py stage` 复制的部署候选。
- 根目录 `LICENSES/` 已移除；第三方组件说明保留在 `THIRD_PARTY_NOTICES.md`，许可证随上游包保留在 `.cache/deps/`。
- 本地现场数据（`bootlog/`、`hwinfo/other/`、`.cache/livecd-results/`、`.cache/fn-drv/`）已移至 `~/project/artifacts/hackintosh/`，对应路径加入 `.gitignore`。

#### 当前安装文件来源核对（以 v0.13.0 官方发布包逐文件 SHA256 对比）

与 `nullarc-v0.13.0-macos26-x86_64.tar.gz` 字节一致的文件：

- （补充）当前 `AirportMtkWlan` 的 `Info.plist` 与官方 v2.4.7 资产一致，但此前的本地二进制来自 pkg/本地副本，与官方资产二进制不同；仓库后续构建使用官方 `AirportMtkWlan-Tahoe-WiFi-v2.4.7.zip` 中的二进制。`AppleMCEReporterDisabler` 的 `Info.plist` 与 `acidanthera/bugtracker` 附件逐字节一致。两项现在都由 `.cache/deps/` 提供。

- `/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/PhxGPU/nvmtl/` 下 `app-profiles.conf`、`libnullarc_air_nir.dylib`、`libphxvcnvt.dylib`、`libvulkan_radeon.dylib`、`libvulkan.1.4.362.dylib`、`nvrm610.conf`、`radeon_icd.json`、`PhxVcnVideoDecoder.bundle` 及两个 Vulkan 符号链接；
- `NVMTLDriver.bundle/` 中 `Contents/Info.plist`、`Contents/MacOS/air-runtime/{libLLVM.dylib,libzstd.1.dylib}`、`Contents/MacOS/{libnmxvt,libnvencvt,libnvmtl_translate}.dylib`、`Contents/Resources/air-runtime/*` 与 `_CodeSignature/CodeResources`；
- `/Library/Video/Plug-Ins/PhxVcnVideoDecoder.bundle`（指向上述系统路径的符号链接）；
- `/Library/Application Support/Nullarc/phx-vcn.sh`；
- `/Library/Extensions/PhxAccel.kext/Contents/Info.plist` 与 `_CodeSignature/CodeResources`；
- 仓库模板/ESP 的 `NMTrust.kext`、`PhxBringup.kext`、`SMCPhxSensor.kext`（与发布包文件一致；现在本地构建时由 nullarc 子模块重新生成）。

非上游原版 / 本地修改或本地生成的文件：

- `NVMTLDriver` 主二进制：本地 15bf profile 适配版（SHA256 `3c302076…`，非发布包 `c9c42a95…`）；
- `PhxAccel` 主二进制：本地关屏/亮度修复版（SHA256 `7164c30a…`，非发布包 `6483a9dc…`）；
- `NMTrustList.kext`：本地重新生成清单，`Contents/Info.plist` 与 `_CodeDirectory` 与发布包不同；
- `PhxCPPC.kext` 1.0.4、`SMCPhxSensor.kext` 本地源码构建产物；
- `/Library/Application Support/Nullarc/{phx-power-tune.sh,phx-zerocopy.sh,phx-m2-rearm.sh,nullarc-boot-orchestrator.sh}`：来自 nullarc 源码树/生成器，不属于 v0.13.0 发布包；其中前三个与当前子模块源码一致，orchestrator 由 `lifecycle_ops.py` 生成；
- `phx-vcnstage`：本地 selector-125 实现编译；`vcn_4_0_2.bin`：来自 Debian firmware 包；
- `/Users/Shared/phx-v2/startup/phx_v2_startup.py` 及 `startup-config.{m2,trial}.json`、`pm-gate.conf`：本地构建/配置（当前部署版 `phx_v2_startup.py` SHA256 `9c4c3f61…`，由子模块源码应用 `src/startup/phx_v2_startup.local.patch` 得到）；`/Users/Shared/phx-v2/gpu/phxctl/phx_boot_bringup` 因该目录 root-only，live 文件需 `sudo` 才能逐项校验；`tools/deploy.py` 按 `phx_v2_startup.py::install_paths()` 的 `root + "/gpu/phxctl/phx_boot_bringup"` 映射校验。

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

## 4. 2026-12-25 18:45 固件桌面与 3D 验证

已完成（2026-12-25）：`~/gpu/staging/` 已同步到 `/Users/Shared/phx-v2`（旧目录备份 `/Users/Shared/phx-v2.backup-20261225-180142`）；`local.nullarc.conf` 的 `ZEROCOPY_ENABLE`、`HWCURSOR_ENABLE`、`POWER_TUNE_ENABLE`、`VCN_ENABLE` 已置 0，18:09 重启日志确认 phase 2/3/4 disabled 并 `completed`；`nvram csr-active-config` 已为 `03080000`；`doctor` 为 HEALTHY（9 PASS / 3 WARN / 0 FAIL，WARN 来自无 sudo 的 seal 检查、VCN 未启用与 fault sysctl）。`/Library/Application Support/Nullarc/` 仍只有 orchestrator；需要 phase 2–4 时再安装 `phx-zerocopy.sh`、`phx-power-tune.sh`、`phx-vcn.sh`、`phx-vcnstage`、`vcn_4_0_2.bin` 与 `/Library/Video/Plug-Ins/PhxVcnVideoDecoder.bundle` 后把对应 ENABLE 改回 1。

已完成（2026-12-25）：15bf 兼容版 `NVMTLDriver` 已安装（CDHash `dc2e7535b29dae3c6535857c98d2c3f71592e335`，swap 备份 `~/gpu/backups/swap-15bf-20261225-182426`）。Metal 3D 已验证：默认设备 `AMD Phoenix captured profile (RADV PHOENIX)`、`all=1`，compute 与离屏三角形渲染读回均正确。

当时 2D 桌面使用固件显示。`debug.nmxaccel_headless=1` 时 `WindowServer` 被 NVMTL 拒绝（日志 `headless GPU: no device for WindowServer`），显示走 `IONDRVFramebuffer`。曾因 allow-list 顺序为 `*` / `!WindowServer`（首匹配使 `!WindowServer` 失效），WindowServer 启动早期（headless 仍为 0）拿到 NVMTL 设备，于 18:29:16 在 CoreAnimation `CA::OGL::Context::push_surface` 触发 SIGABRT（崩溃报告 `WindowServer-2026-12-25-182931.ips`），重登后留下白屏/software 回退。2026-12-25 18:45 已将 `/Library/GPUBundles/nvmtl-allow.txt` 改为 `!WindowServer` 在前、`*` 在后（备份 `~/gpu/config/nvmtl-allow.txt.bak.20261225-184448`）。

后续 M2 启动已验证 WindowServer 的 Metal 合成与 HiDPI 输出。固件桌面仍用于启动失败后的恢复。[部署与验收](#部署与验收)

## 5. 回滚

- ESP 配置/kext：仍按原手工/备份流程恢复；本次统一部署工具不触碰 ESP。
- 当前 NullArc 系统侧回滚：使用 `sudo ~/gpu/deploy/deploy.py rollback ~/gpu/backups/deploy-<时间> --apply`；备份清单位于备份目录 `manifest.json`。
- 2026-12-26 整合前的旧 `~/gpu` 全量归档在 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`（包含旧 ESP 备份、旧 `tools/`、`build/`、`staging/`、`release/`、`archive/`、`backups/`、旧状态与配置）。需要恢复历史部署脚本或 15bf/PhxAccel 旧备份时从该目录取用。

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

## 11. 2026-12-25 22:49 M2 黑屏与旧恢复方案（截至 23:29）

22:34 和 23:20 两次黑屏时，背光亮，CoreGraphics 在线显示数为 0。手动重启 WindowServer 后恢复。旧编排器曾在检测到显示离线时自动重启 WindowServer，23:29 又将历史离线日志加入触发条件。23:31 实测发现此条件会命中已经激活 Metal 的会话。当前编排器已移除自动重启 WindowServer 的逻辑。

22:51 正常启动时，静止桌面的 `zc_flips` 持续为 0，旧脚本因此跳过续期。现行续期条件见第 12 节。历史操作和备份位置见[黑屏排查记录](bringup-log.md#2026-12-25-2249-m2-黑屏与旧恢复方案截至-2329)。

## 12. 2026-12-26 M2 启动交接和 2D 验收

复核 22:34、22:51、23:20、23:31 四次启动，释放前面板都仍关闭，释放后均打开。正常的 22:51 也有离线和无效显示日志。23:31:49 原 WindowServer 已激活 Metal 合成器，23:31:53 编排器在在线数为 1 时依据历史日志重启了它。23:32 仍进入 DRR、PM、VCN 和零拷贝阶段。黑屏的最初诱因仍待实机定位。

00:53 的试启暴露了固定等待 20 秒再开启零拷贝的问题。WindowServer 在 00:53:38 就选择了 2880×1800 缩放模式。原生拷贝只能处理与 2560×1600 面板尺寸一致的帧，驱动给缩放首帧的时间只有 2 秒。旧版直到 00:53:57 才准备好零拷贝，错过了首帧期限。

当前启动脚本沿用 v2 设备和队列检查。在 `nvaccelfb=1`、`nvaccelfb=3`、`phxagdc=1` 后各等 1 秒，释放前复查面板。启用 HiDPI 试验和零拷贝时，先用原生拷贝验证首帧，再准备同步零拷贝。持续观察至少 20 秒，要求原 WindowServer 激活 AMD Metal、主显示在线、head 0 出现非单色帧。缩放模式还要求实际交付并锁存缩放帧。同一画面停滞且连续三次检测到提交失败计数增加时进入回退。01:14 单次试启完成接管，登录后另遇到窗口管理异常。

启动失败时停止后续阶段。只有本次启动新确认的 M2 故障才返回 76。编排器复核 PhxAMDFB 和登录前状态，撤销续期标记，关闭零拷贝、翻转和 AGDC，清除并核验 `phxfb-boot`，再请求重启一次。日志不足或探测结果不确定时跳过续期。独立续期脚本还要求显示与原 PID 连续稳定 15 秒，允许静止桌面零翻转。

### 部署与验收

以下命令使用目标机 `~/gpu/deploy/deploy.py`（由 `python3 tools/deploy.py stage` 安装）。它统一管理 runtime/startup/config/phxaccel/nvmtl 与 M2 操作；ESP/EFI 不在此工具范围。已完成验收且日志显示本次启动 `M2 REARM OK` 的机器可直接核对[亮度和窗口状态](#登录后背光变暗与桌面空间异常的对照)。

1. 先确认 staged payload 与 live 一致（只读；root-only 的 startup 需 sudo）：

   ```bash
   ~/gpu/deploy/deploy.py status
   sudo ~/gpu/deploy/deploy.py check
   ```

   如提示 `runtime`、`startup` 或 `config` 漂移，执行统一应用（逐文件原子替换并写备份清单；失败自动回滚）：

   ```bash
   sudo ~/gpu/deploy/deploy.py apply runtime startup config --apply
   ```

2. 安装后先从固件桌面启动，确认可以登录、内屏和指针正常。2026-12-26 00:43 已观察到 `firmware desktop`，系统仅提供 2560×1600 原生 1× 模式。`phxfbhires`、`phxfbhidpitrial=1` 均已传入，PhxAMDFB 在启动时还会检查一次性变量 `phxfb-boot`。
3. 在固件桌面进入单次 M2 试验。`m2 trial` 会核对已安装 runtime/startup 版本和本次启动状态，暂停续期，把 `phxboot-m2` 改名为 `phxboot-m2.trial` 或沿用已暂停的标记，写入并核验 `phxfb-boot=1`。看到 `M2 TRIAL READY` 后手动重启。

   ```bash
   sudo ~/gpu/deploy/deploy.py m2 trial
   ```

4. M2 登录后确认内屏、鼠标和窗口响应正常。在系统设置的“显示器”中确认 HiDPI 缩放，必要时选回此前的 1440×900。在这次试启会话中执行下面的命令，看到采样提示时连续拖动普通窗口 3 秒。

   ```bash
   sudo ~/gpu/deploy/deploy.py m2 accept
   ```

5. `m2 accept` 在采样前后检查 HiDPI 和主屏上可见的普通窗口，并沿用 `phx-m2-rearm.sh` 的连续健康检查；核验 NVRAM 写入成功后恢复 `phxboot-m2` 并打印 `M2 ACCEPTED`。
6. 单次变量由驱动在启动时消耗，验收前自动续期处于暂停状态。单次启动黑屏时，若系统未自动回退，重新开机预期回到固件桌面。需要恢复安装前的文件时，使用统一回滚命令或从旧归档取回：

   ```bash
   sudo ~/gpu/deploy/deploy.py rollback ~/gpu/backups/deploy-<时间> --apply
   ```

### 菜单栏切换但应用窗口没有出现

01:14 试启时主屏在线、鼠标正常，多个应用的窗口位于屏幕内，CoreGraphics 却将其标为未上屏。若再次遇到同样现象，先在当前用户会话检查近 10 秒日志。

```bash
/usr/bin/log show --last 10s --style compact --predicate 'process == "WindowManager" AND (eventMessage BEGINSWITH "Failed to find display for space" OR eventMessage BEGINSWITH "No display for space")' | tail -10
```

如果窗口仍不可见且日志持续出现上述错误，可手动让系统重载当前用户的 WindowManager 代理一次。恢复后切换并拖动窗口，复查错误是否停止。此次操作保留了 WindowServer 和应用会话。

```bash
/bin/launchctl kill TERM "gui/$(id -u)/com.apple.WindowManager.agent"
```

### 登录后背光变暗与桌面空间异常的对照

在这块原生 120 Hz 内屏上，`DRR_ENABLE=1` 会在 M2 交接后追加 60 Hz 模式。01:14 和 01:32 两次启动都在模式表刷新后重新绑定内屏并恢复了 255/1024 的背光值，约一秒后出现空间映射错误。[调暗时的实机时间线](bringup-log.md#2026-12-26-0132-m2-续期后登录调暗)

14:19 启动时保留 `phxdrr-off`，DRR 通知计数为 0。初始化时背光曾短暂降至 255/1024，395 毫秒后恢复至 1024/1024，此时用户桌面尚未启动。登录后至 14:26，背光保持满值，显示器移除和 WindowManager 空间映射错误均为 0。此次结果支持模式表重枚举与两种症状有关，仍需复测多次启动及休眠唤醒。[首次对照结果](bringup-log.md#2026-12-26-1419-跳过-drr-模式表刷新后的首次启动)

在已完成 M2 续期的 120 Hz 桌面，创建以下标记可跳过追加 60 Hz 模式。标记从下次启动起持续生效。

```bash
sudo /usr/bin/touch /Users/Shared/gpu/phxdrr-off
```

先记下滑块位置。下次登录后保持亮度滑块不动，观察一分钟并打开两个窗口。核对亮度、窗口显示、1440×900 HiDPI 和 120 Hz。预期 `debug.phxfb_drr=0`，DRR 通知计数为零，活动刷新率为 120000 mHz，续期日志有本次启动的 `M2 REARM OK`。若仍调暗，在移动滑块前采集一次背光读数，手动调节后再采集一次。

```bash
/usr/sbin/sysctl debug.phxfb_drr debug.phxfb_zerocopy debug.phxfb_zc_async debug.phxfb_zc_scaled_handed
/usr/sbin/ioreg -r -c PhxAMDFB -d1 -l -w0 | grep -E '"PhxFB(BacklightDiag|DrrNotifyCount|RefreshMilliHz)"'
/usr/bin/tail -5 /var/log/phx-m2-rearm.log
```

若要恢复配置文件中 `DRR_ENABLE=1` 提供的 60 Hz 选项，移除此标记后重启。

```bash
sudo /bin/rm /Users/Shared/gpu/phxdrr-off
```

### 背光淡出/休眠唤醒自动测试

`tools/display/backlight_sleep_test.py` 在已登录图形桌面（本机或同用户 SSH）自动验证 `PhxAccel`（二进制 SHA256 `fa73783f…`）：

- 确认驱动二进制 SHA256 `fa73783f...`、UUID `C8E25CE7...` 已加载；
- 用 `DisplayServicesSetBrightness` 设置 `640/1024`、`832/1024`，断言 `PhxFBBacklightDiag.user` 跟随且走线性亮度通道，最后恢复原亮度；
- 用 `pmset displaysleepnow` + `caffeinate -u -t 1` 扫描多组延迟，断言每次唤醒后 `user` 不变、`active == user`、`dim=0`、`pwr=1`、`PhxDark=No`，完整休眠轮次 `restores` 增加；
- 检查 `debug.phxfb_zerocopy=1`、`debug.phxfb_zc_faults=0`；
- 原始事件、`pmset` 日志和 summary 写入 `~/gpu/test-results/backlight-sleep-<timestamp>/`。

```bash
python3 tools/display/backlight_sleep_test.py
```

2026-12-26 21:37 在 SSH 会话下 26/26 项通过（7 轮休眠唤醒，`restores` 5→12）。`pmset displaysleepnow` 会直接进入 `pwr=0`，不覆盖 AppleBacklightDisplay 在空闲休眠前的淡出通道；淡出状态机由离线单测覆盖，唤醒旧帧的视觉检查留待本机慢动作观察。
