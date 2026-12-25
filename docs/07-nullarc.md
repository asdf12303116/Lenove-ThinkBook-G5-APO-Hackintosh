# Radeon 780M 桌面部署与 nullarc 核验

三张 SSDT 的 EFI 已安装到内置 ESP，并成功从内置硬盘进入桌面。nullarc v0.13.0 的 EFI 侧和系统侧组件均已安装，系统侧组件完成一次重启检查。PhxBringup/NMTrust 正常加载，PhxAccel 尚未加载；V2 startup/claim 启动项未部署。继续保留 Ventoy 镜像作为回退，沿用现有 SMBIOS 与 BIOS 默认 4 GB UMA。

当前内置 EFI 的 v0.13.0 试验配置已从内置盘重启验证。CPU 名称正确显示为 Ryzen 7 7840H，NMTrust 与 PhxBringup 已加载，PhxBringup 报告 build 36 / stage V2；780M 显示为 4 GB。AirportMtkWlan 保持可用，默认路由仍走 `en1`。2026-12-25 重启后，PhxAccel 仍未加载，`system_profiler` 报告 `Kernel Extension Info: No Kext Loaded`，内屏仍由 `IONDRVFramebuffer` 驱动。GPU 的 `phx-startup` 为 1，只有 service 位；没有 `nmxgpu-claimed`、队列 adoption 或 claim 证据。系统侧 V2 startup 目录与 LaunchDaemon 也尚未安装。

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

目标机统一从 `~/gpu` 运行 `tools/nullarc-ctl`。`tools` 链接到 `nullarc-0.13.0/tools`，`release/` 保存原包、官方清单、发布说明及本机制作的兼容包，`backups/` 保存安装前的 OpenCore 备份。此前使用的 `tools/nullarc-ctl.sh` 是另一套组件安装器，其 `audit` 检查范围与 `doctor` 不同。[CLI 入口](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/tools/nullarc-ctl) · [安装实现](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/tools/nullarc_ctl/lifecycle_ops.py)

```sh
cd ~/gpu
./tools/nullarc-ctl doctor
./tools/nullarc-ctl install --dry-run --release-tarball release/nullarc-v0.13.0-ctl.tar.gz
```

原包提供多列 `MANIFEST.txt`，CLI 读取 `MANIFEST.json`、`MANIFEST` 或 `SHA256SUMS`。本机先按官方 `SHA256SUMS.txt` 校验原包、清单和发布说明，再按 `MANIFEST.txt` 核对 56 项，包括两个 Vulkan 链接及其目标。兼容副本将 `Library/Extensions/PhxAccel.kext` 移到 CLI 查找的 `Extensions/PhxAccel.kext`，另生成 `MANIFEST.json`。CLI 按链接目标的文件内容计算摘要，连同原始清单共核验 57 项。官方校验值适用于原包。

本次预检通过 5 个签名目标，计划部署 NVMTLDriver、nvmtl、PhxAccel，补全 `/Library/GPUBundles/nvmtl` 链接并同步 NMTrustList。CLI 计划加入 `libnullarc_air_nir.dylib`，将唯一 CDHash 从 7 个增至 8 个，重建 AuxKC 时包含原有 5 项。上游发布清单的 9 个 CDHash 还覆盖单独的 VCN 解码插件。[发布说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/RELEASE-v0.13.0.md)

该标签的安装文档仍标为 v0.4.0，参考环境是 ThinkBook 16 G6 AHP、macOS 26.7.2（25G332）和 Lilu 1.7.3+。本机系统 Lilu 为 1.7.2，当前仓库模板也锁定 1.7.2。[安装说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/INSTALL.md)

本机沿用 Lilu 1.7.2。依赖锁和内置 EFI 的版本核对见[实机记录](bringup-log.md)。

重启后 `system_profiler SPHardwareDataType` 与 `sysctl machdep.cpu.brand_string` 均显示 `AMD Ryzen 7 7840H with Radeon 780M Graphics`。内置 EFI 的 RestrictEvents NVRAM 项 `revcpu=1`、`revcpuname=AMD Ryzen 7 7840H with Radeon 780M Graphics` 和 `revpatch=sbvmm,cpuname` 已生效。

## 后续验证

正式安装需要管理员权限，在 `~/gpu` 执行 `sudo ./tools/nullarc-ctl install --apply --release-tarball release/nullarc-v0.13.0-ctl.tar.gz`。完成后运行 `./tools/nullarc-ctl doctor`，核对 `nmtrust_list`、`nvrm610_conf` 和 `auxkc`。本次仅完成预检。

`~/gpu/fw` 已备齐 Debian `firmware-amd-graphics` 20261124-1 的 9 个启动固件和 `vcn_4_0_2.bin`。启动固件通过 v0.13.0 尺寸检查，VCN 通过上游脚本的 SHA256 检查。`sudo ./phxctl/phx_boot_bringup layout` 可只读核对本机内存布局。[V2 固件表](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/INKERNEL-MESBOOT-NO-PHXDEBUG.md) · [Debian 固件](https://deb.debian.org/debian/pool/non-free-firmware/f/firmware-nonfree/)

SMCPhxSensor、V2 启动配置和 LaunchDaemon 需另行部署。当前固件显示路径要求在登录前完成 GPU 队列初始化和 claim。重启后核对 `phx-boot-state=2`、`phx-startup=31`、PhxAccel 加载及 Metal 渲染。[V2 启动流程](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/V2-STARTUP.md)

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
