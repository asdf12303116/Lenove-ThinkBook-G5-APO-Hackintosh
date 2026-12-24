# USB、键盘与触摸板

本轮先验证能否进入 Recovery 图形界面，进入后再检查输入设备。触摸板在 OpenCore Picker/OpenShell 中没有驱动，因此**故障恢复不能只依赖触摸板**。

## 分层可用路径

| 阶段 | 目标输入 | 实现 |
| --- | --- | --- |
| OpenCore Picker | USB 键盘、内置键盘 | 固件键盘协议 + `KeySupport=true`；`Ps2KeyboardDxe.efi` 提供内置 PS/2 键盘 |
| OpenShell | 内置键盘（最好也能用 USB 键盘） | `Ps2KeyboardDxe.efi` + UEFI Shell |
| Recovery | USB 键盘/鼠标、内置键盘、触摸板 | 原生 USB HID；`VoodooPS2Controller` + `VoodooPS2Keyboard`；VoodooI2C 栈 |
| 故障恢复 | 至少一种键盘 + 一种指针设备 | USB 键鼠兜底；内置键盘/触摸板不依赖外接设备 |

## 键盘

- 内置键盘：`VoodooPS2Controller.kext` + `VoodooPS2Keyboard.kext`；
- **不加载** `VoodooPS2Mouse.kext`、`VoodooPS2Trackpad.kext`，也不加载 VoodooPS2 自带的 `VoodooInput.kext`，避免与 I2C 触摸板的 `VoodooInput` 冲突；
- Picker 使用 `KeySupport=true`，不加载 `OpenUsbKbDxe.efi`（`ocvalidate` 明确禁止它与 KeySupport 共用，也禁止与 `Ps2KeyboardDxe.efi` 共存）；
- 若 Picker 中内置键盘无反应，先用 USB 键盘完成启动，再检查 `Ps2KeyboardDxe.efi` 和固件 USB/PS2 模拟设置。

## 触摸板

本机 DSDT 确认：

- 设备：`_SB.I2CA` 下的 `TPD0`/`TPD4`/`TPD5`/`TPD6`/`TPD7`/`TPD8` 之一（由 `OGNS` 系统内存区的 `THPD` 字段选择，具体见 [02-acpi.md](02-acpi.md)）；
- `_CID=PNP0C50`，I2C 控制器 `_SB.I2CA`（`AMDI0010`），地址 `0x15`（ELAN）或 `0x2C`（SYNA/CIRQ）；
- GPIO：`_SB.GPIO`，pin 8，Level/ActiveLow/ExclusiveAndWake；
- `_STA` 需要 `TPOS >= 0x60` 且 `THPD` 匹配，当前通过 DSDT `_OSI → XOSI` 及 `SSDT-XOSI` 使 `OSTP()` 在 Darwin 下设置 `TPOS=0x70`，见 [02-acpi.md](02-acpi.md)。

驱动组合：`VoodooI2C.kext` + 内置 `VoodooI2CServices`/`VoodooGPIO`/`VoodooInput` + `VoodooI2CHID.kext`。当前未设置 `-vi2c-force-polling`。旧版日志显示 `SYNA2BA6` 已发布，仍需验证实际输入。GPIO pin 8 与 HPET 的传统 IRQ 8 不能仅凭编号判定冲突。

如果进入 Recovery 后触摸板不工作：

1. 先确认 USB 鼠标可用，不要卡在无指针状态；
2. 检查 `SSDT-XOSI` 是否加载、ACPI Patch 是否只改了 DSDT；
3. 对照日志检查 `I2CA` 和实际启用的 TPD 设备是否出现在 IOService 中；
4. 如果启动稳定但触摸板没有响应，再添加 `-vi2c-force-polling` 做对照；
5. 只有确认是 GPIO/中断问题时，才考虑额外 `SSDT-GPIO` 或参考仓库中的 VoodooI2C 修改版，不能一开始就换用二次修改的驱动。

## USB

- 保留所有原生 XHC 根集线器，不加载 xHCI 专用补丁或 USB 端口映射，先确认原生 USB-A 口、U 盘、USB 键鼠在 Picker 和 Recovery 中稳定；
- Wujie 在旧 ACPI 配置下已实测，对 Recovery 停滞无改善；该结果不代表当前三 SSDT 配置。当前优先完成新配置的 Recovery 启动验证，只有日志明确显示 USB 掉盘、根镜像读取错误或 xHCI 超时，才重新评估 xHCI 方案；
- Recovery 稳定后再用 USBToolBox 或 ACPI 端口信息制作本机端口映射，避免 15 端口限制；
- 安装阶段优先使用原生 USB-A 口，暂不依赖 USB4/Type-C。

## 有线网络

`RealtekRTL8111.kext` 驱动板载 RTL8168，用于 Recovery 联网下载安装器或后续安装。MT7921 无线不在本阶段范围；如果安装环境没有有线网络，需要另备完整离线安装器。
