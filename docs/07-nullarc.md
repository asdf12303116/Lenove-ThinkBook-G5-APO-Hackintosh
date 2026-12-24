# 后续 GPU 阶段：nullarc

Recovery 阶段使用固件显示，目标是进入恢复实用工具。完成基础安装后再接入 [AgnoyZ/nullarc](https://github.com/AgnoyZ/nullarc)。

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
