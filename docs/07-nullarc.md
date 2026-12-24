# 后续 GPU 阶段：nullarc

Recovery 阶段使用固件显示，目标是先进入恢复实用工具。参考顺序先看同为 Ryzen 7 7840HS + Radeon 780M 的设备；GPU 加速方案放在 Recovery 之后。

## 同款 CPU 参考：TongFang 7840HS

[TongFang 7840HS Hackintosh](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/tree/6758dda) 已运行 macOS 26.7.2（Darwin 25.6.0，25G332），CPU、780M PCI ID 和目标系统版本都与本机接近。该 EFI 使用 `SSDT-EC-USBX-LAPTOP`、`SSDT-PLUG-ALT`、`SSDT-ENTP`、背光和电池表，并启用 `apfs_aligned.efi`。其安装说明针对已安装系统启动，没有记录 Recovery 引导结果。

该机加载 VoodooI2C 全栈和 `PhxXhciKick`。维护者记录触摸板靠轮询工作，GPIO 中断仍未打通；`PhxXhciKick` 的用途是修复系统运行后的 ring 1 中断导致的 USB 输入延迟。这些信息与本机 NoI2C 对照相符，但不能证明该 kext 能修复 Recovery 根镜像读取。该 EFI 的 APFS UEFI 驱动也面向从 APFS 系统卷启动；本机 BaseSystem 位于 Ventoy exFAT 数据分区，现有画面已显示内核 APFS 模块启动，不能仅凭同方使用 `apfs_aligned.efi` 就判定本机缺少该驱动。

## Recovery USB 参考：Lecoo N155A

[Lecoo N155A 2025](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh) 使用 Ryzen 7 H 255、Zen 4 和 Radeon 780M，并已运行 macOS 26.6.2。处理器型号与本机不同，但其 README 针对 USB 启动掉盘和停在 `validate_root_image` 的记录比 GPU 加速部分更贴近当前停滞。它以 `WujieXhciIntx.kext` 加 `wujiexhci=1` 为主力 USB 修复，并要求首次安装从原生 USB-A 口启动。其 SSD 是 YMTC PC41Q，本机是 UMIS NVMe；该仓库使用的 `NVMeFix.kext` 不据此移植。

据此准备了本地 `build/OpenCore-Wujie.img`。它从本机常规 EFI 基线单独加入 Wujie kext 与 boot arg，保留当前 I2C 和 ACPI 配置，SHA256 为 `dc92dd93911be332f15b2902725daa59addf3ba774346aa7f57030861dadf40f`。上游 kext 二进制 SHA256 为 `416b2e4576f74546415cd2106f1808719869fc229129a8dacfcc6d8edffb6cfd`，仅存放在被忽略的 `.cache/deps/reference-lecoo-n155a-main/`。该 IMG 仍只含 EFI，BaseSystem 和 chunklist 留在 Ventoy exFAT 数据分区。尚未实机验证。

N155A README 的主力 `config.plist` 同时启用 `PhxBringup` 与 `PhxCPPC`。其 `config.rescue.plist` 只禁用 `PhxCPPC`、追加 `-phxfboff`，仍启用 `PhxBringup`；文档把它用于进入桌面后 GPU 黑屏回退。它不是关闭 GPU kext 的 Recovery 配置。

## 安装阶段 GPU 参考：MECHREVO WUJIE15XA 8745HS

[MECHREVO WUJIE15XA 8745HS](https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh) 的安装要点明确要求在安装器启动参数加 `-phxbringupoff`，去掉该项目为 GPU 注入使用的 AMFI 参数；进入系统后再安装 nullarc GPU 部分。其发布 EFI 默认启用 `PhxBringup.kext`，所以 `-phxbringupoff` 是该 kext 的安装阶段关闭开关，不是整机禁用核显。该仓库为 Ryzen 7 8745HS + 780M，与本机同属 Zen 4 Phoenix。

本机当前 Recovery EFI 已没有 `PhxBringup`、`PhxCPPC`、WhateverGreen 或 NootedRed，`DeviceProperties → Add` 为空，boot-args 中没有 GPU 注入参数。`UEFI → Output → ProvideConsoleGop=true` 让启动早期使用固件 GOP。因而本机已经不加载第三方 GPU 接管驱动；加 `-phxbringupoff` 不会再关闭额外组件，也不会禁用 Recovery 内核自带的显示驱动。内屏依赖固件 GOP 提供早期画面，不能把它当作可移除的第三方加速 kext。

## Recovery 的显示路径

本地 `BaseSystem.dmg` 的 `SystemVersion.plist` 标明 macOS 26.6.2（25G83），内核为 Darwin 25.6.0。`BaseSystemKernelExtensions.kc` 包含按 PCI 显示类别匹配的 `IONDRVFramebuffer`。两个内核集合均未发现 `PhxBringup` 或 `PhxAccel`。实机是否已加载这个通用帧缓冲驱动，仍需启动日志确认。

AgnoyZ/nullarc 的 v2 匹配本机 `1002:15BF`。冷启动先执行 `earlyInitAll()`，等用户态首次调用 `adoptQueue` 才执行完整硬件初始化。接管显示的 `PhxAMDFB` 属于系统侧 `PhxAccel`，`-phxfboff` 也由它读取。当前 Recovery 缺少这套系统组件，单独注入 `PhxBringup` 无法验证显示接管。[PCI 匹配](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxbringup/v2/Info.plist) · [启动逻辑](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxbringup/v2/PhxBringupService.cpp#L374) · [显示逻辑](https://github.com/AgnoyZ/nullarc/blob/75869bb213c258e46b2b5ff04909781cbb2342b4/src/phxaccel/accel/phxfb.cpp#L4784)

小新与 Lecoo 的日用 EFI 都启用了 `PhxBringup`，两者的 `UEFI → Output` 均与本机一致。小新的加速验证包含已安装的系统组件，Lecoo 的救援配置支持退回固件显示。先用固件 GOP 分辨率做 Recovery 对照，测试方法见[实机记录](bringup-log.md)。[小新说明](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c0b81c2d10627d41cfab9aac34152242) · [Lecoo 说明](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh)

## 安装后的目标

- 核显：Radeon 780M `1002:15BF` / gfx1103；
- 基线：macOS Tahoe 26.x，nullarc v0.12.0 或后续发布；
- 需要同时具备 EFI 侧内核扩展和 macOS 系统侧组件，单独复制 EFI 不会完成 GPU 加速。

## 接入原则

1. 以 nullarc 发布包内 `docs/INSTALL.md` 和 `tools/nullarc-ctl` 为准，不照搬旧版教程；
2. 当前 nullarc 主线使用 `NMTrust.kext` + `NMTrustList.kext` 维持严格 AMFI/Library Validation，**不要同时启用 `AMFIPass.kext` 或 `amfi=0x80`、`amfi_get_out_of_my_way=0x1`**；
3. 先完成 Recovery 和基础系统安装，再单独引入 `PhxBringup.kext`、`NMTrust.kext`、可选的 `PhxCPPC.kext`，每加一个都单独重启验证；
4. 修改 EFI 的 `boot-args` 后，按 nullarc 当前版本要求同步其启动配置摘要/封印，避免启动门禁失败；
5. 系统侧安装、AuxKC 重建、`NVMTLDriver.bundle` 更新使用 nullarc 自带工具，不在本仓库手写覆盖脚本；
6. Recovery 阶段当前使用 `AMFIPass.kext`、`amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` 和 `csr-active-config=7F080000`；进入 nullarc 阶段时按 `docs/INSTALL.md` 移除 `AMFIPass` 和 AMFI 参数，改为 `NMTrust.kext`，保留 `7F080000`（或按 nullarc 的 SIP 文档调整）。

待 Recovery 实机通过后，再新增独立的 `gpu-nullarc` 配置档案和验证记录。
