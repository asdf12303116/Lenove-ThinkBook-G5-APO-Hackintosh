# Changelog

## [Unreleased] - 2026-12-26 NullArc 部署整合与 NVMTL 入库

- Git 配置与历史身份修正：恢复全局 `user.name=Chen`、`user.email=a675750333@gmail.com`；重写主仓库 `d34257e..26bb5a7` 与 nullarc `7de0bfaf..7aad3e24` 范围内的错误作者/提交者身份（保留原始提交时间和内容），强推后 nullarc 新 tip 为 `d6b515a5`，主仓库随后提交子模块指针更新；旧 tip 保留本地 `backup/pre-identity-fix-20261226` 标签。清理子模块残留 `fix/v2-m2-15bf-target` 分支/配置和 nullarc 重复本地分支。
- `NVMTLDriver.bundle` 纳入当前仓库构建：`tools/build_kexts.py --with-nvmtl` 使用子模块 `src/nmplugin`、`vulkan_headers`（commit `b32b336a…`）和 `nullarc_release_v0130` 的伴生资源编译/签名到 `build/nvmtl/NVMTLDriver.bundle` 与 `build/nvmtl/manifest.json`；本次产物主二进制 `ebe1db59…`、CDHash `46bbdbba…`。
- nullarc 子模块追加 `d6b515a5 fix(nmplugin): match NVMTL devices by supported GPU profile` 与 `163b9723 fix(smcphx): read fan RPM from ITE IT5571 tachometer on 21J2`（基于 `v0.14.0` / `7de0bfaf`），并推送到 `asdf12303116/nullarc` 的 `fix/display-hidpi-backlight-wake` 分支。
- `SMCPhxSensor.kext` 升级到 1.3.0（tip `163b9723`）：21J2 上 `GZFD.WMAE` 缺失时回退到只读 ITE IT5571 内部 tachometer（SIO `0x4E/0x4F` + I2EC XRAM `0x181E..0x1821`，`RPM = 2156250 / count`，先校验芯片 ID `0x5571`），保留原 `GZFD.WMAE` 首路径与 fail-closed；不写 EC/PWM。离线测试、重建 `build/kexts/SMCPhxSensor.kext` 与 `build/EFI` 通过，live ESP 尚未同步，待重启实机验证风扇读数。
- `versions.lock.json` / `tools/fetch_deps.py` 新增 `vulkan_headers` 固定 zip 与 `nullarc_release_v0130` 官方 tarball，支持 `type: "tar"` 解压与校验；`MacKernelSDK` 等继续由项目 `.cache/deps` 管理，不再依赖 `~/gpu` 内副本。
- 新增 `tools/deploy.py`、`src/deploy/` 配置模板、`src/deploy/GPU-README.md` 与 `tests/test_deploy.py`：`stage` 从仓库构建准备 `~/gpu/payload`、安装副本 `~/gpu/deploy/deploy.py` 和最新版 `~/gpu/tools/nullarc/`；`status`/`check` 只读比较，`apply --apply`/`rollback --apply` 带备份事务与部分失败自动回滚；组件为 `runtime`、`startup`、`config`、`phxaccel`、`nvmtl`，另保留 `m2 trial/accept/restore`。ESP/EFI 明确不纳入该工具。
- 修复 `deploy.py` 的 `phx_boot_bringup` 目标路径：改为与 `phx_v2_startup.py::install_paths()` 一致的 `/Users/Shared/phx-v2/gpu/phxctl/phx_boot_bringup`（原缺 `gpu/` 导致 `check` 误报 MISSING）；新增目标路径回归测试并同步部署文档。
- 精简并增强 `tools/deploy.py` 检查：`copyright.txt` 不再进入 payload 或 `startup` 检查（startup 15 项）；manifest 去掉重复的 `raw_sha256`/名称判断，统一用 `sha256` + 可选的 `normalized_sha256`；`check` 新增 bundle 附带文件、PhxAccel AuxKC UUID/路径、NMTrustList 中 NVMTL 与 VCN 插件 CDHash 校验；`apply phxaccel` 在主程序一致但 AuxKC 不一致时重新构建 AuxKC，`apply nvmtl` 在主程序一致但信任链缺失时仅修复信任链。`tests/test_deploy.py` 扩至 6 项并全部通过。
- 移除旧的用户态亮度恢复代理 `local.nullarc.brightness`：先备份 `~/Library/LaunchAgents/local.nullarc.brightness.plist`、`~/Library/Application Support/Nullarc/{phx-brightness,brightness.plist}` 与日志到 `~/gpu/backups/pre-brightness-agent-20261226-232344/`，执行 `launchctl bootout gui/501/local.nullarc.brightness` 并移出原文件；`local.nullarc.boot`、`local.nullarc.phx-m2-rearm` 与 EFI 启动项保留。跨重启亮度由 `PhxAccel` 的 `phxfb-brightness` 负责，待重启验证。
- 新增自恢复逻辑 `b6c0b85`（nullarc）：`phx-zerocopy.sh` 首次故障写 `phxzc-auto` + `phxzc-off`，orchestrator 下一干净启动自动清除瞬态 `phxzc-off` 重试一次，稳定 60 秒后清 `phxzc-auto`，二次故障升级为持久 `phxzc-off`；`m2_fail()` 首次失败保留 `phxboot-m2` 并写 `phxboot-m2.retry`，固件桌面启动时 orchestrator 自动 arm 一次 `phxfb-boot=1`，`phx-m2-rearm.sh` 在 `M2 REARM OK` 后清除 retry 标记，二次失败才真正 disarm。`tests/test_nullarc_ctl.py` 与新增 `tests/test_zerocopy_recovery.py` 全部通过；父仓库已更新子模块并重建 `build/runtime`，待 root `apply runtime --apply` 安装。
- 新增只读传感器 TUI `tools/sensors_tui.py`（Python 标准库 `curses`，不依赖 root 或额外包）：读取 `debug.phx_smc_*` 显示 CPU/GPU 温度与功耗、两路风扇 RPM/count、backend/chip、错误计数、load、峰值和 sparkline；支持 `q`/`p`/`r`、`--ascii`、`--interval`、`--history` 和 `--once`。新增 `tests/test_sensors_tui.py`（7 项）并在伪终端验证交互退出，`--once` 实测显示 ITE IT5571 `0x5571` 与双风扇字段。
- `nvmtl` 组件调用最新版 `nullarc-ctl swap --allow-unlisted-cdhash` 与 `trust-sync --extra-binary <VCN 插件>`，保留 9 个唯一 CDHash，不运行官方 v0.14 `setup`/`install` 安装器；`phx-vcnstage` 使用忽略 Mach-O `LC_UUID` 的比较规则。
- 清理并重构 `~/gpu`：旧目录完整归档到 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`；新 `~/gpu` 仅保留 `deploy/`、`payload/`、`tools/nullarc/`、`backups/`、`state/`、`logs/` 与 `README.md`。本次只读检查 runtime/config/phxaccel 一致，startup 因 root-only 在非 root 下待 sudo 检查，nvmtl 显示待应用的新构建；未触碰 ESP 或 live 系统文件。

## [Unreleased] - 2026-12-26 仓库目录与依赖整理

- 根目录 `EFI/` 迁移为 `templates/EFI/` 脱敏静态骨架；生成的 ACPI、`config.plist` 与 kext 统一输出到 `build/EFI`。
- `src/kexts/nullarc/` 以 git submodule 引入自己的 fork 分支 `fix/display-hidpi-backlight-wake`；新增 `tools/build_kexts.py` 本地编译 nullarc kext、WujieXhciIntx、`phx-vcnstage`、`phx_boot_bringup`。
- `versions.lock.json` 与 `fetch_deps.py` 新增 MacKernelSDK、Lilu/VirtualSMC DEBUG SDK、Debian AMD 固件包，并支持 `.deb` 提取。
- 运行时脚本、启动配置、固件由 `build_efi.py` 重建到 `build/runtime/`、`build/firmware/`、`build/bin/`；`phx_v2_startup.py` 使用 `src/startup/phx_v2_startup.local.patch` 保留本机几何/控制台差异。
- 上游及本地 kext 二进制不再被模板跟踪；移除根目录 `LICENSES/` 并更新 `THIRD_PARTY_NOTICES.md`；更新部署与安装来源记录，本地实验数据移至 `~/project/artifacts/hackintosh/`。
- nullarc 子模块历史压缩为 4 个逻辑提交（当时 tip `f71f8238`，tree 与压缩前 `89229c8d` 完全一致）；随后分支更名为 `fix/display-hidpi-backlight-wake`，并新增背光淡出/休眠恢复与唤醒首帧防闪提交 `af491831`。上游同步策略为只跟踪正式 release tag，2026-12-26 已 fetch `v0.14.0`（`7de0bfaf`）并把 5 个本地提交 rebase 到该 release，当前 tip `f70d7497`；同时移除本地 `common.py` 中与 v0.14.0 trust plan 不兼容的 VCN optional trust 条目，upstream `test_onboarding_setup_oc_patch.py`、`test_installer_transaction.py`、`test_nullarc_ctl.py` 全部通过。生成的运行时脚本与 live 字节一致，未运行 v0.14.0 安装器、未改动 live 系统。
- `AirportMtkWlan` 2.4.7 与 `AppleMCEReporterDisabler` 1.2 改为由 `versions.lock.json` 锁定的上游依赖；移除 `src/kexts/` 中对应本地副本，`fetch_deps.py` 过滤 zip 的 `__MACOSX` 元数据。
- 新增 `tools/display/backlight_sleep_test.py`，自动验证 PhxAccel 亮度目标通道及休眠唤醒恢复；2026-12-26 在 SSH 下 26/26 通过，唤醒旧帧视觉检查留给本机慢动作观察。

## [Unreleased] - macOS 已安装并进入桌面

- 导入脱敏硬件摘要与 28 张原始 DSDT/SSDT 反编译结果；
- 保留 `SSDT-CPUR`，合并 Darwin 专用 `EC` 和 `USBX`，将 `SSDT-XOSI` 的模拟范围收窄到 Darwin 下的 `Windows 2015` 查询。
- 恢复全部原厂 SSDT 和 PCIe 电源方法，保留原生 `EC0`、HPET 资源逻辑和 USB 根集线器。
- 添加 OpenCore 1.0.8 配置模板：AMD 26.x 内核补丁、MacBookPro16,1 SMBIOS 占位、Recovery 调试参数；
- 添加基础输入栈：PS/2 键盘、VoodooI2C + VoodooI2CHID 触摸板、VoodooPS2 键盘；
- 按 Recovery 最小集保留基础输入和有线网卡，不启用 NVMeFix；
- 按 7840 参考配置与 nullarc `Sample.plist` 加入 Recovery 阶段的 `AMFIPass.kext`、`RestrictEvents.kext`、AMFI 放行参数与 `csr-active-config=7F080000`。
- 添加依赖锁文件、构建/校验/生成 SMBIOS 脚本和文档；
- 添加 Ventoy A 模式：`ExFatDxe.efi` + espack 生成 GPT/FAT16（额外 128 MiB）`OpenCore-EFI.img`，Recovery 放在 Ventoy exFAT 数据分区；移除未采用的 FAT32 备用镜像和 B 模式全量镜像；
- 启用 OpenCanopy 图形化 Picker（主题 `Acidanthera\Chardonnay`）；
- 旧版实机已进入图形 Picker 和 Recovery 内核，观察到 16 个逻辑 CPU 与输入设备服务发布，尚未确认进入恢复实用工具。
- `ocvalidate 1.0.8` 静态校验通过。
- Recovery 文档版本基线更新为本地 BaseSystem 元数据 macOS 26.6.2（25G83，Darwin 25.6.0）；BIOS UMA 默认值记录为 4 GB。
- 旧 ACPI 配置下 Wujie 实测无效。三张 SSDT 配置在 Recovery 中确认键盘、触摸板和有线网络可用。系统安装后首次向导输入无响应，重启后恢复，已完成初始化并进入桌面。
- 核对 AgnoyZ/nullarc v0.13.0 的 GPU PCI 匹配；确认 `install/install.sh` 是旧版残留，并以 `tools/nullarc-ctl.sh` 完成 audit 和零改动 dry-run。
- 已从内置硬盘 EFI 独立启动 macOS；机器 EFI 中的 AirportMtkWlan 2.4.7 在 Wi-Fi `en1` 加载并建立默认路由，该 Kext 尚未同步至仓库模板。
- 内置 EFI 的 nullarc v0.13.0 NMTrust/PhxBringup 和 Ryzen 7 7840H 名称覆盖已重启验证；PhxAccel、NMTrustList 和 Metal 系统组件已安装，待重启加载验证。
- 复核 Lilu 和其余 kext 的官方稳定版；锁定依赖均已是当前稳定版，Lilu 1.7.3 尚无正式 release 包。
- 确认 `tools/validate.sh` 自动使用 `.cache/tools/iasl`；完整静态验证通过，包括 ACPI 编译、两份配置的 `ocvalidate`、引用和脱敏检查。
