# Recovery ACPI 配置与依据

本机固件提供 1 张 DSDT 和 27 张 SSDT。OpenCore 保留全部原厂表，`ACPI → Delete` 为空。仅在 DSDT 中将 `_OSI` 改名为 `XOSI`，再按下列顺序加载三张表。原始反编译结果和哈希见[原表目录](../hwinfo/acpi/original/)与[表清单](../hwinfo/acpi/tables.csv)。

| 启用的表 | 作用 |
| --- | --- |
| [SSDT-CPUR](../src/acpi/SSDT-CPUR.dsl) | 为 `\_SB.PLTF.C000` 至 `C00F` 的 16 个 `ACPI0007` 设备提供传统 `Processor` 对象。旧版实机日志已显示 16 个逻辑 CPU |
| [SSDT-EC-USBX](../src/acpi/SSDT-EC-USBX.dsl) | 为 Darwin 补充 `EC` 兼容节点和 `USBX` 供电属性，保留原生硬件控制器 |
| [SSDT-XOSI](../src/acpi/SSDT-XOSI.dsl) | 仅在 Darwin 下对 `Windows 2015` 查询额外返回真，保留触摸板枚举所需的固件分支 |

## 硬件 EC、兼容节点与 USB 供电

| 路径 | 标识 | 行为 |
| --- | --- | --- |
| `\_SB.PCI0.LPC0.EC0` | `PNP0C09` | [原厂硬件控制器](../hwinfo/acpi/original/dsdt.dsl#L5469)，使用 I/O 端口 `0x62`、`0x66`，`_STA` 返回 `0x0F`。`_REG` 负责通知电源、电池和上盖设备 |
| `\_SB.PCI0.LPC0.EC` | `ACID0001` | 提供 macOS 兼容节点，不声明硬件资源，不接管 `EC0` 的方法 |
| `\_SB.USBX` | `_ADR = 0` | `_DSM` 提供 USB 睡眠、唤醒的供电属性及端口电流上限，两组取值均为 `0x13EC`、`0x0834` |

新表的两个节点都调用原生 `_OSI("Darwin")`，匹配时 `_STA` 返回 `0x0F`，其他系统返回 `0`。原生 `EC0` 不改名、不隐藏。`USBX` 不做端口映射，也不改变 XHC 控制器或根集线器的可见性。供电参数沿用原模板，实际 USB 稳定性仍需实机验证。

## XOSI 与触摸板枚举

[DSDT 的模块级代码](../hwinfo/acpi/original/dsdt.dsl#L12498)将 `TSOS` 初始化为 `0x75`。若此时能解析改名后的 `XOSI`，对 `Windows 2009`、`Windows 2015` 的查询可依次将它改为 `0x50`、`0x70`。在本次 ACPICA 按 DSDT、OEM SSDT、附加 SSDT 顺序加载时，读到的初值为 `0x75`。实际值取决于解释器加载时序。`GPIO._STA` 要求 `TSOS >= 0x70`，[I2CA._STA](../hwinfo/acpi/original/dsdt.dsl#L13487) 还要求 `\_SB.IC0E == 1`。

[PCI0._INI](../hwinfo/acpi/original/dsdt.dsl#L1317) 调用 [OSTP()](../hwinfo/acpi/original/dsdt.dsl#L701)。首次执行时，若存在查询方法但所有 Windows 查询都返回假，`OSTB` 和 `TPOS` 保持零。最后一项 `Windows 2015` 命中后，两者均为 `0x70`。因此只需在 Darwin 下为该项返回 `Ones`。其余查询和非 Darwin 环境全部交给原生 `_OSI(Arg0)`。改名的范围仍是整张 DSDT，包含 `CondRefOf` 和调试字符串，新增 SSDT 中的 `_OSI` 不受影响。

`\_SB.I2CA` 下六个候选设备共用 `_CID=PNP0C50` 和 GPIO pin 8。每个 `_STA` 都要求 `TPOS >= 0x60` 且 `THPD` 匹配。[THPD](../hwinfo/acpi/original/dsdt.dsl#L618) 是系统内存区 `OGNS` 中的 8 位字段，独立于 `EC0` 与兼容节点 `EC`。

| 设备 | `_HID` | `THPD` | I2C 地址 |
| --- | --- | --- | --- |
| `TPD0` / `TPD6` | `ELAN06FA` | `0x15` / `0x06` | `0x15` |
| `TPD5` / `TPD7` | `SYNA2BA6` | `0x05` / `0x07` | `0x2C` |
| `TPD4` / `TPD8` | `CIRQ1080` | `0x04` / `0x08` | `0x2C` |

旧版日志中的 `SYNA2BA6` 对应两个候选节点。安装后在 IOACPIPlane 中确认活动节点为 `I2CA.TPD7`，IOService 中该节点下有 `VoodooI2CHIDDevice`。当前配置在 Recovery 中已确认触摸板可用，具体手势待验证。[桌面记录](bringup-log.md)

## HPET 与传统 IRQ

[HPET._CRS](../hwinfo/acpi/original/dsdt.dsl#L5129) 描述 IRQ 0、8 和 `0xFED00000` 起始、长度 `0x400` 的内存区域。`HPEN` 来自 [PMIO 索引字段](../hwinfo/acpi/original/dsdt.dsl#L416)。在 `OSTP()` 之后模拟调用 [HPET._STA](../hwinfo/acpi/original/dsdt.dsl#L5110)，再读取 [RTC](../hwinfo/acpi/original/dsdt.dsl#L5224) 和 [TMR](../hwinfo/acpi/original/dsdt.dsl#L5269) 的 `_CRS`，结果如下。

| 初始 HPEN | OSTB | HPET._STA | 求值后 HPEN | RTC / TMR 声明的 IRQ |
| --- | --- | --- | --- | --- |
| 1 | `0x70` | `0x0F` | 1 | 均不声明 |
| 1 | `0` | `0x01` | 0 | 8 / 0 |
| 0 | `0` 或 `0x70` | `0x01` | 0 | 8 / 0 |

`HPEN=1` 且 `OSTB < 0x40` 时，原生 `HPET._STA` 会清除 `HPEN`。XOSI 可以影响 `OSTB`，无法保证硬件已开启 HPET。Windows 硬件报告中 HPET 已分配 IRQ 0，RTC 和 TMR 仅列出 I/O 端口。上述模拟与 Windows 记录都不能确定 macOS 运行时的寄存器值。触摸板的 GPIO pin 8 与传统 IRQ 8 分属不同的资源描述，编号相同不足以判定冲突。

[小新 AHP9 的 HPET 方案](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c/EFI/OC)在 Darwin 下固定报告 HPET 状态和资源，并调整传统 IRQ 声明以规避潜在的资源冲突。其五条补丁在本机这版原始 DSDT 各命中一次，其他 OEM SSDT 均未命中。

| 目标 | Find（十六进制） | 效果 |
| --- | --- | --- |
| `PCI0.HPET._STA` | `0B5F535441` | 改名为 `XSTA`，由附加表在 Darwin 下返回 `0x0F` |
| `PCI0.HPET._CRS` | `065F435253` | 改名为 `XCRS`，由附加表提供 IRQ 0、8 及相同 MMIO 范围 |
| `LPC0.PIC._CRS` | `2204007900` | 清除 IRQ 2 声明 |
| `LPC0.RTC.BUF1` | `2200017900` | 清除 IRQ 8 声明 |
| `LPC0.TMR.BUF1` | `2201007900` | 清除 IRQ 0 声明 |

当前配置沿用固件分支，桌面 IOService 中可见 `HPET → AppleHPET`，触摸板同时使用 GPIO 引脚 8。旧版 Recovery 停滞的原因仍待确认。

## 参考机型的取舍

| 参考配置 | XOSI 与触摸板 | HPET 补丁 |
| --- | --- | --- |
| [Redmi Book Pro 15 2023](https://github.com/Yiozolm/EFI/blob/516d20ae2/README.md) | 从禁用改为启用。作者为 `TSOS` 和 `TPOS` 条件[重写 XOSI](https://github.com/Yiozolm/EFI/blob/516d20ae2/EFI/OC/ACPI/SSDT-XOSI.dsl)，限制在 Darwin 下模拟 Windows。其 ELAN 设备还使用专用资源表和轮询 | 无 |
| [同方 7840HS 初版](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/blob/1be92d741/DRIVERS.md) | 初版已禁用，作者称另行处理 Windows 判定。[后续提交](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/commit/6758dda39)清理禁用项。该机另有 `I2CD.TPD0` 专用表，未公开判定替代细节 | 无 |
| [Lecoo N155A](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh/tree/bb26920ed) | 公开初版未配置，`TPDD` 使用修改版 VoodooI2C 和轮询 | 无 |
| [无界 15XA](https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh/tree/f10800f4c) | 公开配置未启用，作者报告 I2C HID 可用 | 无 |
| [小新 AHP9](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c) | 公开初版未配置，触摸板待验证。其 `LPC0.EC` 与本机使用相同路径和标识 | 上述五条及配套 SSDT |
| [Firebat U6C](https://github.com/luuumi-dev/firebat-u6c-hackintosh-efi/tree/abec07cea) | 表和改名均禁用，作者报告手势可用 | 无 |
| [机械革命翼龙 15 Pro](https://github.com/NekoMirra/phoenix-hackintosh-toolkit/tree/32ee330/efi/OC) | 启用 XOSI 和配套改名 | 采用 `\HPET` 路径，两条方法改名在本机均无匹配 |

## 原厂表诊断与验证边界

原厂 28 张表单独加载时，ACPICA 在 [ssdt5](../hwinfo/acpi/original/ssdt5.dsl) 报告 `GP18.SATA` 缺失（`AE_NOT_FOUND`）。[ssdt15](../hwinfo/acpi/original/ssdt15.dsl) 的 `GPP6._S0W`、`GPP6._PRW`、`GPP6.WLAN.PCIC`、`GPP6.WLAN._S0W` 和 `GPP7.DEV0._RMV` 产生五处 `AE_ALREADY_EXISTS`。

旧版删除这两张表并通过 `SSDT-PCIPWR` 补回部分 PCIe 电源方法，实机仍未进入 Recovery。当前恢复原表以保留固件实现。对原始 DSDT 副本应用配置中的改名并修正校验和后，用 `acpiexec -l` 联合加载该副本、27 张 OEM SSDT 和三张附加表，诊断与原厂基线一致。加载计数不代表所有对象都已成功建立。实际启动进度见[实机记录](bringup-log.md)。
