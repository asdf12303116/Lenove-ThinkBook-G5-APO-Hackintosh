# USB、键盘与触摸板

Recovery 中已确认键盘和触摸板可用。首次进入初始化向导时两者一度无响应，重启后恢复。Picker 和 OpenShell 依赖键盘操作。

## 分层可用路径

| 阶段 | 目标输入 | 实现 |
| --- | --- | --- |
| OpenCore Picker | USB 键盘、内置键盘 | 固件键盘协议 + `KeySupport=true`；`Ps2KeyboardDxe.efi` 提供内置 PS/2 键盘 |
| OpenShell | 内置键盘（最好也能用 USB 键盘） | `Ps2KeyboardDxe.efi` + UEFI Shell |
| Recovery | USB 键盘/鼠标、内置键盘、触摸板 | 原生 USB HID；`VoodooPS2Controller` + `VoodooPS2Keyboard`；VoodooI2C 栈 |
| 故障恢复 | 至少一种键盘 + 一种指针设备 | USB 键鼠兜底；内置键盘/触摸板不依赖外接设备 |

## 键盘

- 内置键盘：`VoodooPS2Controller.kext` + `VoodooPS2Keyboard.kext`；
- 音量/静音键：经 PS/2 进入 VoodooPS2Keyboard，使用 macOS 原生音量 OSD；
- 亮度键：`BrightnessKeys.kext` 1.0.3（依赖 Lilu，Kernel → Add 位于 `VoodooPS2Keyboard.kext` 之后）把 DSDT `_Q8E/_Q8F` 的 ACPI Video `Notify(LCD, 0x86/0x87)` 转换为 ADB 亮度键事件，触发 macOS 原生亮度 OSD，并交给现有 `PhxAMDFB` 背光通路执行。其他 Fn+WMI/VPC 热键暂未接入；
- **不加载** `VoodooPS2Mouse.kext`、`VoodooPS2Trackpad.kext`，也不加载 VoodooPS2 自带的 `VoodooInput.kext`，避免与 I2C 触摸板的 `VoodooInput` 冲突；
- Picker 使用 `KeySupport=true`，不加载 `OpenUsbKbDxe.efi`（`ocvalidate` 明确禁止它与 KeySupport 共用，也禁止与 `Ps2KeyboardDxe.efi` 共存）；
- 若 Picker 中内置键盘无反应，先用 USB 键盘完成启动，再检查 `Ps2KeyboardDxe.efi` 和固件 USB/PS2 模拟设置。

## 触摸板

本机 DSDT 确认：

- 设备：`_SB.I2CA` 下的 `TPD0`/`TPD4`/`TPD5`/`TPD6`/`TPD7`/`TPD8` 之一（由 `OGNS` 系统内存区的 `THPD` 字段选择，具体见 [02-acpi.md](02-acpi.md)）；
- `_CID=PNP0C50`，I2C 控制器 `_SB.I2CA`（`AMDI0010`），地址 `0x15`（ELAN）或 `0x2C`（SYNA/CIRQ）；
- GPIO：`_SB.GPIO`，pin 8，Level/ActiveLow/ExclusiveAndWake；
- `_STA` 需要 `TPOS >= 0x60` 且 `THPD` 匹配，当前通过 DSDT `_OSI → XOSI` 及 `SSDT-XOSI` 使 `OSTP()` 在 Darwin 下设置 `TPOS=0x70`，见 [02-acpi.md](02-acpi.md)。

驱动组合：`VoodooI2C.kext` + 内置 `VoodooI2CServices`/`VoodooGPIO`/`VoodooInput` + `VoodooI2CHID.kext`。桌面实测活动节点为 `TPD7`（`SYNA2BA6`，`PNP0C50`）。`ioreg -r -n TPD7 -l -d 1` 显示 `i2cAddress = 44`（`0x2C`）、`Interrupt Mode = GPIO`、`gpioPin = 8`。当前未设置 `-vi2c-force-polling`。

如果进入 Recovery 后触摸板不工作：

1. 先确认 USB 鼠标可用，不要卡在无指针状态；
2. 检查 `SSDT-XOSI` 是否加载、ACPI Patch 是否只改了 DSDT；
3. 对照日志检查 `I2CA` 和实际启用的 TPD 设备是否出现在 IOService 中；
4. 如果启动稳定但触摸板没有响应，再添加 `-vi2c-force-polling` 做对照；
5. 只有确认是 GPIO/中断问题时，才考虑额外 `SSDT-GPIO` 或参考仓库中的 VoodooI2C 修改版，不能一开始就换用二次修改的驱动。

## USB

- 保留所有原生 XHC 根集线器，不加载 xHCI 专用补丁或 USB 端口映射，先确认原生 USB-A 口、U 盘、USB 键鼠在 Picker 和 Recovery 中稳定；
- Wujie 在旧 ACPI 配置下未改善 Recovery 停滞。当前桌面 daily 配置已加入 `WujieXhciIntx.kext`（仅在桌面生效，`MinKernel 25.0.0`、`MaxKernel 25.99.99`、`Arch x86_64`），boot-args 追加 `wujiexhci=1`；Recovery 配置不包含该 kext。它在加载 45 秒后把 AMD xHCI 切到 INTx，运行时可用 `sysctl debug.wujiexhci=0/1` 切回 MSI/INTx，计数见 `debug.wujiexhci_irqs/_spurious/_storms`。
- Recovery 稳定后再用 USBToolBox 或 ACPI 端口信息制作本机端口映射，避免 15 端口限制；
- 安装阶段优先使用原生 USB-A 口，暂不依赖 USB4/Type-C。

## 有线网络

`RealtekRTL8111.kext` 驱动板载 RTL8168，用于 Recovery 联网下载安装器或后续安装。MT7921 无线不在本阶段范围；如果安装环境没有有线网络，需要另备完整离线安装器。
