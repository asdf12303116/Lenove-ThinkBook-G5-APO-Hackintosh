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

本机桌面为 macOS 26.7.5（25G450），Darwin 25.6.0。内屏以 2560×1600 运行，`ioreg -r -c IOFramebuffer -d 1` 显示 `IONDRVFramebuffer`。系统报告 15 MB 显存，未启用 Metal 加速。BIOS UMA 仍按 4 GB 记录。后续冷启动时复核输入和网络。[实机记录](bringup-log.md)

## AgnoyZ/nullarc v0.13.0 核验结果

已核对发布资产 `nullarc-v0.13.0-macos26-x86_64.tar.gz`，SHA256 为 `2edd2c41a21f4ede7ccfa0ce12e14f735661c5622ff5ccec719d6e200b56b60f`。包内 `PhxBringup.kext` 和 `PhxAccel.kext` 的 `IOPCIMatch` 均包含 `0x15bf1002`，匹配本机 Radeon 780M。系统重启后尚无 PhxAccel attach 或 Metal 加速证据。[发布页](https://github.com/AgnoyZ/nullarc/releases/tag/v0.13.0)

发布包内的 `install/install.sh` 是上游旧版残留，不作为 v0.13.0 的安装入口。v0.13.0 使用源码树中的 `tools/nullarc-ctl.sh`，由它调用 Python 安装器。发布 tarball 含 EFI 和系统组件目录，但不含 `tools/nullarc-ctl.sh` 及其 Python 实现；应从同一 v0.13.0 源码树取得控制脚本，再把解压后的发布目录传给 `--stage-dir`。[控制脚本](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/tools/nullarc-ctl.sh) · [安装器说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/tools/installer/README.md)

该标签的安装文档仍标为 v0.4.0，参考环境是 ThinkBook 16 G6 AHP、macOS 26.7.2（25G332）和 Lilu 1.7.3+。本机系统 Lilu 为 1.7.2，当前仓库模板也锁定 1.7.2。[安装说明](https://github.com/AgnoyZ/nullarc/blob/v0.13.0/docs/INSTALL.md)

本机实际安装为 macOS 26.7.5（25G450），Darwin 25.6.0；系统运行 Lilu 1.7.2。该 release 安装文档列 Lilu 1.7.3+。本轮按用户决定使用当前正式版 Lilu 1.7.2 继续部署；PhxBringup 和 NMTrust 已在 EFI 阶段加载，系统侧安装现已完成并待重启验证。Lilu 官方 latest release 仍是 1.7.2，主分支 changelog 已列出 1.7.3 条目但没有对应正式 release 包。[Lilu Releases](https://github.com/acidanthera/Lilu/releases) · [Lilu Changelog](https://github.com/acidanthera/Lilu/blob/master/Changelog.md)

依赖锁和内置 EFI 的候选版本已复核。Lilu 1.7.2、VirtualSMC 1.3.8、RestrictEvents 1.1.6、ForgedInvariant 1.5.0、VoodooPS2 2.3.7、VoodooI2C 2.9.1、RealtekRTL8111 3.0.0 都是当前官方稳定版；机器 EFI 另有 AirportMtkWlan 与 AirportMtkBtPatcher 2.4.7。`fetch_deps.py` 已重新验证 12 个锁定依赖的 SHA256，全部命中缓存。安装前 v0.13.0 控制脚本 `audit --json` 返回 `ok: true`，没有现有 nullarc 组件，AuxKC 中有 3 个需要保留的项目。完整发布目录的 `install --dry-run` 成功生成系统 GPU、NMTrust、PhxAccel、EFI 和 daemon 计划，并报告 0 次文件改动。

重启后 `system_profiler SPHardwareDataType` 与 `sysctl machdep.cpu.brand_string` 均显示 `AMD Ryzen 7 7840H with Radeon 780M Graphics`。内置 EFI 的 RestrictEvents NVRAM 项 `revcpu=1`、`revcpuname=AMD Ryzen 7 7840H with Radeon 780M Graphics` 和 `revpatch=sbvmm,cpuname` 已生效。

## 下一步

系统组件已安装并通过 NMTrustList 审计，接下来需要按 v0.13.0 的 V2 startup contract 部署 owner-controlled runner、明确 startup config 并加入开机任务，然后在下一次重启的 pre-login claim window 内验证队列 adoption、claim 与 PhxAccel attach。当前桌面已登录，不能在本次启动中补做 claim。当前面板由固件 `IONDRVFramebuffer` 驱动，对应 V2 文档允许的 firmware desktop 路径。启动配置和 LaunchDaemon 需要写入 `/Users/Shared` 与 `/Library/LaunchDaemons`，后续执行时会需要管理员授权。

EFI 侧 NMTrust/PhxBringup 已实机加载，`ioreg -r -w0 -c PhxBringup` 报告 `phx-build=36`、`phx-stage=V2`。系统安装器已部署 PhxAccel 0.3、NMTrustList 1.0.0、NVMTLDriver 和 `PhxGPU/nvmtl` 资源。安装后审计 `ok: true`，NMTrustList 清单没有 missing、stale 或 unreadable 项，9 个受信映像对应 7 个唯一 CDHash；AuxKC 共 5 项，含 PhxAccel、NMTrustList 和原有 3 项。2026-12-25 重启后，`kmutil showloaded` 只有 NMTrust 与 PhxBringup，没有 PhxAccel；`system_profiler SPDisplaysDataType` 报告 `Kernel Extension Info: No Kext Loaded`。`PhxBringup` 的 `phx-startup=1` 仅表示 service started，未显示 compute/gfx queue 或 claimed 位。目标机没有 `/Users/Shared/phx-v2/startup` 或对应 LaunchDaemon；源码树中的 `phx_v2_startup.py` 虽存在，但没有配置和受监督的开机任务。当前用户桌面已打开，官方 v0.13.0 V2 startup 说明要求在 pre-login claim window 内执行，不能把晚到的 SSH 会话当作等价验证。首次安装因控制器没有预装 `PhxGPU/nvmtl` 资源而自动回滚；补齐完整发布树后重试成功。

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
