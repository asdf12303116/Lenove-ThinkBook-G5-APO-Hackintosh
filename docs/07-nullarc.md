# 后续 GPU 阶段：nullarc

本阶段（Recovery）**不加载** GPU 驱动。进入系统并完成基础安装后，再按下述方向接入 [AgnoyZ/nullarc](https://github.com/AgnoyZ/nullarc)。

## 目标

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

## 不在本仓库做的事

- 不预置 nullarc 二进制或系统侧驱动；
- 不把 GPU 驱动问题混入 Recovery 引导排查；
- 不声称本仓库的 Recovery 配置已经验证 780M 加速。

待 Recovery 实机通过后，再新增独立的 `gpu-nullarc` 配置档案和验证记录。
