# Radeon 780M 桌面部署与 nullarc 核验

三张 SSDT 的 EFI 已安装到内置 ESP，并成功从内置硬盘进入桌面。沿用现有 SMBIOS 和 BIOS 默认 4 GB UMA，保留 Ventoy 镜像作为回退。

2026-12-26 已整合 NullArc 部署并清理 `~/gpu`：实际部署管理目录为 `~/gpu/`，包含 `deploy/deploy.py`、`payload/`、最新 `tools/nullarc/`、`backups/`、`state/` 与 `README.md`；旧目录（固定 v0.13 `tools/`、`release/`、`staging/`、`build/`、`archive/`、旧 deploy 脚本与历史备份）完整归档到 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`。完整目录映射、备份路径和仍需 sudo 的步骤见 [部署目录](09-deployment.md) 与 `~/gpu/state/staged.json`。

## 仓库构建与已安装文件来源（2026-12-26）

- nullarc 源码作为 git submodule 放在 `src/kexts/nullarc/`，固定到自己的 fork `asdf12303116/nullarc` 的 `fix/display-hidpi-backlight-wake` 分支（当前 tip `163b9723`：在 release `v0.14.0` / `7de0bfaf` 基础上含 7 个本地提交，包括 M2/HiDPI 启动守卫、背光休眠/恢复、唤醒首帧防闪、`fix(nmplugin): match NVMTL devices by supported GPU profile`，以及 `fix(smcphx): read fan RPM from ITE IT5571 tachometer on 21J2`；原 5 个显示/启动提交 tip 曾为 `f70d7497`，历史压缩 tip 曾为 `f71f8238`）。EFI 使用的 `NMTrust`、`PhxBringup`、`PhxCPPC`、`SMCPhxSensor` 由 `tools/build_kexts.py` 从子模块源码本地编译；`PhxAccel` 可通过 `build_kexts.py --with-phxaccel` 额外编译；`NVMTLDriver.bundle` 由 `build_kexts.py --with-nvmtl` 编译到 `build/nvmtl/`。上游同步策略为只跟踪正式 release tag（当前基准 `v0.14.0`，对应 `7de0bfaf`），main 上中间提交暂不处理。v0.14.0 源码同步未运行安装器，live 系统与已安装运行时未变；v0.14.0 installer 的 trust plan 仅基于 staged `PhxGPU`，不含 `Library/Video/Plug-Ins` 的 VCN 插件路径，统一部署工具通过最新版 `nullarc-ctl trust-sync --extra-binary <VCN 插件>` 保留 live 9 个唯一 CDHash。
- 构建依赖统一锁定在 `versions.lock.json` 并下载到 `.cache/deps/`：新增 MacKernelSDK（commit `3f750085caa17ec3a7880f11c11bf4f48cd6a164`）、Lilu 1.7.2 DEBUG SDK、VirtualSMC 1.3.8 DEBUG SDK、Debian `firmware-amd-graphics 20261124-1` 固件包、AirportMtkWlan 2.4.7 官方 Tahoe WiFi-only 资产、AppleMCEReporterDisabler 1.2 上游附件、`vulkan_headers`（commit `b32b336a4e540ca06c830c48deee337b6f5bca20`）与官方 `nullarc_release_v0130` tarball（SHA256 `2edd2c41…`）。`fetch_deps.py` 支持 zip、tar.gz、单文件和 Debian `.deb` 提取，并过滤 zip 中的 `__MACOSX`/`._*` 元数据。`AirportMtkWlan` 此前通过 pkg/本地副本安装（本地二进制与官方资产不同），仓库构建现统一使用官方锁定资产；`AppleMCEReporterDisabler` 的 Info.plist 与上游附件一致。两者不再作为 `src/kexts/` 本地文件跟踪；Vulkan-Headers 与 release tarball 也不再从 `~/gpu` 读取。
- 本地专属源码：`src/tools/phx-vcnstage/phx-vcnstage.cpp`（selector-125 实现，编译到 `build/bin/phx-vcnstage`；nullarc 上游未跟踪该源码/二进制，`tools/phxctl/vcnboot.cpp` 使用 debug selector 104/105，不是等价替代）；`src/startup/` 保存 `startup-config.{m2,trial}.json`、`pm-gate.conf` 及对子模块 `tools/phx_v2_startup.py` 的本机几何/控制台补丁（应用后复制到 `build/runtime/startup/`）；`src/deploy/` 保存部署配置模板（LaunchDaemon plist、Preferences 配置、`nvmtl-allow.txt`）与 `~/gpu/README.md` 模板。
- 根目录 `LICENSES/` 已移除，第三方组件说明集中在 `THIRD_PARTY_NOTICES.md`；本地现场数据移至 `~/project/artifacts/hackintosh/`。
- 2026-12-26 逐文件 SHA256 核对结果：与 v0.13.0 发布包完全一致的主要是 `PhxGPU/nvmtl` 资源/库、`PhxVcnVideoDecoder.bundle`、`phx-vcn.sh` 以及模板中的 `NMTrust`/`PhxBringup`/`SMCPhxSensor` kext；`NVMTLDriver` 主二进制为本地 15bf 适配版（当前仓库从 v0.14.0 子模块重新编译到 `build/nvmtl/NVMTLDriver.bundle`，主二进制 `ebe1db59…`、CDHash `46bbdbba…`；live 仍为旧本地构建 `3c302076…`），`PhxAccel` 为本地关屏/亮度修复版，`NMTrustList` 为本地生成；`phx-power-tune.sh`、`phx-zerocopy.sh`、`phx-m2-rearm.sh` 来自 nullarc 源码树，`phx-vcnstage` 与 `vcn_4_0_2.bin` 为本地实现/固件包。完整清单与 hash 见 [部署目录](09-deployment.md) 的“已安装文件来源”小节。

内置 EFI 已通过重启验证。CPU 显示为 Ryzen 7 7840H，NMTrust、PhxBringup、PhxAccel 和 SMCPhxSensor 已加载，PhxBringup 报告 build 36 / stage V2，780M 显示为 4 GB。AirportMtkWlan 的默认路由走 `en1`。V2 claim 已完成，`phx-startup=31`、`phx-boot-state=2`，运行时 NMTrust 为 8 个唯一 CDHash，内屏分辨率为 2560×1600。

## 桌面检查

在已安装系统的终端运行以下只读命令。Recovery 的 26.6.2（25G83）仅标识安装介质，桌面系统版本以 `sw_vers` 为准。

```sh
sw_vers
uname -r
system_profiler SPDisplaysDataType
csrutil status
kmutil showloaded | grep -Ei 'Lilu|AMFIPass|NMTrust|PhxBringup|PhxAccel|VoodooPS2|VoodooI2C|RealtekRTL8111'
```

本机桌面为 macOS 26.7.5（25G450），Darwin 25.6.0。内屏以 2560×1600 运行。首次进入桌面时系统报告显存 15 MB，加载 PhxBringup 后报告 4 GB。两次检查均使用 `IONDRVFramebuffer`。[实机记录](bringup-log.md)

## AgnoyZ/nullarc v0.13.0 核验结果

已核对发布资产 `nullarc-v0.13.0-macos26-x86_64.tar.gz`，SHA256 为 `2edd2c41a21f4ede7ccfa0ce12e14f735661c5622ff5ccec719d6e200b56b60f`。包内 `PhxBringup.kext` 和 `PhxAccel.kext` 的 `IOPCIMatch` 均包含 `0x15bf1002`，匹配本机 Radeon 780M。系统重启后尚无 PhxAccel attach 或 Metal 加速证据。[发布页](https://github.com/AgnoyZ/nullarc/releases/tag/v0.13.0)

目标机统一从 `~/gpu/tools/nullarc/tools/nullarc-ctl` 运行最新版 nullarc 工具；该目录由 `tools/deploy.py stage` 从项目子模块复制（保留 `tools/` 与 `src/nmtrust/` 相对布局）。`~/gpu/payload/` 保存待部署快照，实际部署/回滚通过 `~/gpu/deploy/deploy.py`。旧 `~/gpu` 的固定 v0.13 工具、发布包、staging 与历史备份已归档到 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`，不再作为部署入口。

```sh
~/gpu/deploy/deploy.py status
sudo ~/gpu/deploy/deploy.py check
sudo ~/gpu/tools/nullarc/tools/nullarc-ctl doctor
```

最新版 `nullarc-ctl` 仍只执行 `swap`/`trust-sync`/`rollback`/`doctor` 等原子操作；不运行 `setup`/`install` 全量安装器。`trust-sync` 必须通过 `--extra-binary /Library/GPUBundles/nvmtl/PhxVcnVideoDecoder.bundle/Contents/MacOS/PhxVcnVideoDecoder` 显式保留 VCN 插件 CDHash，`tools/deploy.py nvmtl` 已内置该参数。

原包提供多列 `MANIFEST.txt`，CLI 读取 `MANIFEST.json`、`MANIFEST` 或 `SHA256SUMS`。本机先按官方 `SHA256SUMS.txt` 校验原包、清单和发布说明，再按 `MANIFEST.txt` 核对 56 项，包括两个 Vulkan 链接及其目标。旧兼容副本曾将 `Library/Extensions/PhxAccel.kext` 移到 `Extensions/PhxAccel.kext` 并生成 `MANIFEST.json`，现已归档；后续按 `07-nullarc`/`09-deployment` 的 staging 与 `nullarc-ctl` 流程重新生成校验发布树，不再使用手工兼容 tarball。官方校验值适用于原包。

该兼容包当时通过 5 个签名目标的检查，运行 `install --apply` 后 `doctor` 确认 `/Library/GPUBundles/nvmtl` 链接正常、磁盘上的 NMTrustList 已包含 AirNIR、8 个唯一 CDHash 与 PhxGPU 一致；发布清单的第 9 个 CDHash 属于单独的 VCN 解码插件。[发布说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/RELEASE-v0.13.0.md)

该标签的安装文档仍标为 v0.4.0，参考环境是 ThinkBook 16 G6 AHP、macOS 26.7.2（25G332）和 Lilu 1.7.3+。本机系统 Lilu 为 1.7.2，当前仓库模板也锁定 1.7.2。[安装说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/INSTALL.md)

本机沿用 Lilu 1.7.2。依赖锁和内置 EFI 的版本核对见[实机记录](bringup-log.md)。

重启后 `system_profiler SPHardwareDataType` 与 `sysctl machdep.cpu.brand_string` 均显示 `AMD Ryzen 7 7840H with Radeon 780M Graphics`。内置 EFI 的 RestrictEvents NVRAM 项 `revcpu=1`、`revcpuname=AMD Ryzen 7 7840H with Radeon 780M Graphics` 和 `revpatch=sbvmm,cpuname` 已生效。

## 恢复 AuxKC 重建

上游 v0.13.0 的 `install` 与 `trust-sync` 共用 `tools/nullarc_ctl/mutate_ops.py`。本机 `kmutil create` 拒绝 `--aux-path`，改用 `-A` 后又提示缺少 25G450 的 KDK。目标机工作副本已改用 `-A`、`--allow-missing-kdk`，显式指定本机内核及两个扩展目录。构建先写入同卷临时目录，检查所需的五个 bundle ID 和原有扩展路径后再替换系统 AuxKC。原始模块和旧 AuxKC 已备份到 `~/gpu/backups/`。重新解压源码会覆盖该本机修复。

此次失败发生在信任清单写入后。用以下命令从同步步骤继续，重启后再用 `sysctl debug.nmtrust_hashes` 核对运行时计数。

```sh
sudo ~/gpu/tools/nullarc/tools/nullarc-ctl trust-sync --apply \
  --extra-binary /Library/GPUBundles/nvmtl/PhxVcnVideoDecoder.bundle/Contents/MacOS/PhxVcnVideoDecoder
~/gpu/tools/nullarc/tools/nullarc-ctl doctor
```

## V2 启动检查

`~/gpu/payload/startup/fw/` 已备齐 Debian `firmware-amd-graphics` 20261124-1 的 9 个启动固件和 `vcn_4_0_2.bin`。启动固件通过 v0.13.0 尺寸检查，VCN 通过上游脚本的 SHA256 检查。当前 payload 中的 `phx_boot_bringup` 可在安装后运行 `layout` 只读核对本机内存布局；旧 `~/gpu/staging` 路径已归档。[V2 固件表](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/INKERNEL-MESBOOT-NO-PHXDEBUG.md) · [Debian 固件](https://deb.debian.org/debian/pool/non-free-firmware/f/firmware-nonfree/)

实机 `layout` 返回 `geometry_valid=1`、`hello_build=36`、`hello_abi=0xc0001`。本机 `fb_phys=0x7a0000000`，而 v0.13.0 的 `phx_v2_startup.py` 固定检查 `0x780000000`。部署前需核对并适配本机的基址、页表、默认页和 TMR 地址。

SMCPhxSensor、V2 启动配置和 LaunchDaemon 需另行部署。当前固件显示路径要求在登录前完成 GPU 队列初始化和 claim。重启后核对 `phx-boot-state=2`、`phx-startup=31`、NMXAccel 和 Metal 渲染。[V2 启动流程](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/V2-STARTUP.md)

部署后的 unified LaunchDaemon 需要在固件 framebuffer 已发布、登录桌面尚未接管时完成 claim。目标机的 WindowServer 在这个阶段会暂时成为 /dev/console owner，startup runner 将 _windowserver 与 loginwindow 同样视为登录前状态。若日志出现 phx-startup=15、phx-boot-state=2 且 kext 全部已加载，优先检查 claim 窗口时序并在修正后重启，让本次启动 journal 重新开始。

## 同款 CPU 参考：TongFang 7840HS

[TongFang 7840HS Hackintosh](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/tree/6758dda) 的参考环境是 macOS 26.7.2（25G332），与本机当前 Recovery（26.6.2，25G83）版本不同。CPU 和 780M PCI ID 接近。该 EFI 使用 `SSDT-EC-USBX-LAPTOP`、`SSDT-PLUG-ALT`、`SSDT-ENTP`、背光和电池表，并启用 `apfs_aligned.efi`。其安装说明针对已安装系统启动，没有记录 Recovery 引导结果。

该机加载 VoodooI2C 全栈和 `PhxXhciKick`。维护者记录触摸板靠轮询工作，GPIO 中断仍未打通；`PhxXhciKick` 的用途是修复系统运行后的 ring 1 中断导致的 USB 输入延迟。这些信息与本机 NoI2C 对照相符，但不能证明该 kext 能修复 Recovery 根镜像读取。该 EFI 的 APFS UEFI 驱动也面向从 APFS 系统卷启动；本机 BaseSystem 位于 Ventoy exFAT 数据分区，现有画面已显示内核 APFS 模块启动，不能仅凭同方使用 `apfs_aligned.efi` 就判定本机缺少该驱动。

## Recovery USB 参考：Lecoo N155A

[Lecoo N155A 2025](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh) 使用 Ryzen 7 H 255、Zen 4 和 Radeon 780M，并已运行 macOS 26.6.2。处理器型号与本机不同，但其 README 针对 USB 启动掉盘和停在 `validate_root_image` 的记录比 GPU 加速部分更贴近旧版的启动现象。它以 `WujieXhciIntx.kext` 加 `wujiexhci=1` 为主力 USB 修复，并要求首次安装从原生 USB-A 口启动。其 SSD 是 YMTC PC41Q，本机是 UMIS NVMe；该仓库使用的 `NVMeFix.kext` 不据此移植。

旧 ACPI 配置下，`build/OpenCore-Wujie.img` 实测未改善 Recovery 停滞。当前三张 SSDT 配置保留原生 USB 根集线器，已经完成安装并进入桌面。[实机记录](bringup-log.md)

N155A README 的主力 `config.plist` 同时启用 `PhxBringup` 与 `PhxCPPC`。其 `config.rescue.plist` 只禁用 `PhxCPPC`、追加 `-phxfboff`，仍启用 `PhxBringup`；文档把它用于进入桌面后 GPU 黑屏回退。它不是关闭 GPU kext 的 Recovery 配置。

## 安装阶段 GPU 参考：MECHREVO WUJIE15XA 8745HS

[MECHREVO WUJIE15XA 8745HS](https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh) 的安装要点明确要求在安装器启动参数加 `-phxbringupoff`，去掉该项目为 GPU 注入使用的 AMFI 参数；进入系统后再安装 nullarc GPU 部分。其发布 EFI 默认启用 `PhxBringup.kext`，所以 `-phxbringupoff` 是该 kext 的安装阶段关闭开关，不是整机禁用核显。该仓库为 Ryzen 7 8745HS + 780M，与本机同属 Zen 4 Phoenix。

本机当前 Recovery EFI 已没有 `PhxBringup`、`PhxCPPC`、WhateverGreen 或 NootedRed，`DeviceProperties → Add` 为空，boot-args 中没有 GPU 注入参数。`UEFI → Output → ProvideConsoleGop=true` 让启动早期使用固件 GOP。因而本机已经不加载第三方 GPU 接管驱动；加 `-phxbringupoff` 不会再关闭额外组件，也不会禁用 Recovery 内核自带的显示驱动。内屏依赖固件 GOP 提供早期画面，不能把它当作可移除的第三方加速 kext。

## Recovery 的显示路径

本地 `BaseSystem.dmg` 的 `SystemVersion.plist` 标明 macOS 26.6.2（25G83），内核为 Darwin 25.6.0。`BaseSystemKernelExtensions.kc` 包含按 PCI 显示类别匹配的 `IONDRVFramebuffer`。两个内核集合均未发现 `PhxBringup` 或 `PhxAccel`。实机是否已加载这个通用帧缓冲驱动，仍需启动日志确认。

AgnoyZ/nullarc 的 v2 匹配本机 `1002:15BF`。冷启动先执行 `earlyInitAll()`，等用户态首次调用 `adoptQueue` 才执行完整硬件初始化。接管显示的 `PhxAMDFB` 属于系统侧 `PhxAccel`，`-phxfboff` 也由它读取。当前 Recovery 缺少这套系统组件，单独注入 `PhxBringup` 无法验证显示接管。[PCI 匹配](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxbringup/v2/Info.plist) · [启动逻辑](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxbringup/v2/PhxBringupService.cpp#L374) · [显示逻辑](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxaccel/accel/phxfb.cpp#L4784)

小新与 Lecoo 的日用 EFI 都启用了 `PhxBringup`，两者的 `UEFI → Output` 均与本机一致。小新的加速验证包含已安装的系统组件，Lecoo 的救援配置支持退回固件显示。旧版固件 GOP 分辨率对照结果见[实机记录](bringup-log.md)。[小新说明](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c0b81c2d10627d41cfab9aac34152242) · [Lecoo 说明](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh)
