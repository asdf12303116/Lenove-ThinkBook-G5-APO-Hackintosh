# ACPI 分析与补丁依据

原始表见 [../hwinfo/acpi/original](../hwinfo/acpi/original)，表清单和哈希见 [../hwinfo/acpi/tables.csv](../hwinfo/acpi/tables.csv)。

## 表清单概况

- DSDT：`CB-01`，修订 2，长度 `0x1215B`；
- 27 张 SSDT：`CB-01`，修订 1 或 2；
- 主要 OEM 为 LENOVO，编译器为 ACPI 4.0。

## 本机关键结论

### 1. 处理器：需要 `SSDT-CPUR`

DSDT 在 `\_SB.PLTF` 下定义了 16 个 `ACPI0007` 设备 `C000`–`C00F`，**没有**传统 `Processor()` 对象。为了让 macOS 正确映射逻辑处理器，`src/acpi/SSDT-CPUR.dsl` 添加 `\_SB.PR00`–`PR0F` 并分别返回对应的 `C000`–`C00F`。

### 2. EC：不需要伪造 `SSDT-EC`

本机原生 EC 为：

```asl
\_SB.PCI0.LPC0.EC0
  _HID = PNP0C09
  _STA = 0x0F
```

它已具备 macOS 需要的 EC 标识和状态，因此**不添加** `SSDT-EC`，避免两个 `PNP0C09` 设备竞争或干扰电池/EC 方法。这一点与部分参考仓库的 `SSDT-EC` 方案不同，以本机表为准。

### 3. HPET/RTC：不启用参考仓库的 rename 补丁

本机 DSDT 中：

- `HPET._CRS` 使用 IRQ 0 与 IRQ 8；
- `RTC._CRS` 在 `HPEN == 1` 时返回不含 IRQ 8 的 `BUF0`，否则返回含 IRQ 8 的 `BUF1`；
- `HPET._STA` 在 `HPEN == 1` 且 `OSTB >= 0x40` 时返回 `0x0F`；
- `OSTP()` 根据 `_OSI("Windows ...")` 设置 `OSTB`。

当 XOSI 让 DSDT 走 `Windows 2015` 分支后，`OSTB=0x70`，HPET 正常启用，RTC 自动让出 IRQ 8。因此本配置**不添加** HPET `_STA`/`_CRS` rename 和 PIC/RTC/TMR IRQ 补丁，减少不必要改动。实机若出现 HPET/RTC 相关 panic，再根据日志回到这一结论复核。

### 4. I2C 触摸板：需要 `SSDT-XOSI`

DSDT 中触摸板有 6 个互斥候选，均使用 `_CID=PNP0C50`，由 EC 变量 `THPD` 决定实际启用哪一个：

| 设备 | `_HID` | `THPD` | I2C 地址 | GPIO |
| --- | --- | --- | --- | --- |
| `TPD0` | `ELAN06FA` | `0x15` | `0x15` | pin 8 |
| `TPD6` | `ELAN06FA` | `0x06` | `0x15` | pin 8 |
| `TPD5` | `SYNA2BA6` | `0x05` | `0x2C` | pin 8 |
| `TPD7` | `SYNA2BA6` | `0x07` | `0x2C` | pin 8 |
| `TPD4` | `CIRQ1080` | `0x04` | `0x2C` | pin 8 |
| `TPD8` | `CIRQ1080` | `0x08` | `0x2C` | pin 8 |

以 `TPD0` 为例：

```asl
Device (TPD0) {
    Name (_HID, "ELAN06FA")
    Name (_CID, "PNP0C50")
    _CRS: I2cSerialBusV2(0x15, ..., "\_SB.I2CA"), GpioInt(..., "\_SB.GPIO", pin 8)
    _STA: If ((TPOS >= 0x60) & (THPD == 0x15)) Return (0x0F) Else Return (Zero)
}
```

`_SB.I2CA` 是 `AMDI0010`，`_STA` 依赖 `TSOS >= 0x70` 和 `IC0E == 1`。驱动使用 `VoodooI2CHID`，按 `PNP0C50` 匹配，不依赖具体厂商 HID。

`TPOS` 由 `OSTP()` 设置；在 macOS 下没有 `_OSI("Windows ...")` 返回真，`TPOS` 保持 0，所有触摸板 `_STA` 都返回 0，触摸板会从 ACPI 中隐藏。因此：

1. 在 `ACPI → Patch` 中把 **DSDT** 内的 `_OSI` 改名为 `XOSI`（`TableSignature=DSDT`，避免影响我们自己的 SSDT）；
2. 添加 `SSDT-XOSI`，对 `Windows 2001` 到 `Windows 2022` 返回真；
3. 这样 `OSTP()` 进入 `Windows 2015` 分支，`TPOS=0x70`，实际匹配 `THPD` 的那个 TPD 设备 `_STA` 返回 `0x0F`。

`_SB.GPIO` 和 `_SB.I2CA` 均已存在，当前不需要额外 `SSDT-GPIO`。首轮启动不强制 VoodooI2C 轮询，先排除 GPIO 轮询造成的启动停滞。如果系统稳定但触摸板没有响应，再单独添加 `-vi2c-force-polling` 做对照。

### 5. 删除一张失效的 OEM SSDT

原始 `ssdt5.dat` 长度为 `0x99`，其内容向 `\_SB.PCI0.GP18.SATA` 添加 `PRT0`。原始 DSDT 的 `GP18` 设备只包含 `NPU`，不存在 `SATA` 子设备。macOS 加载这张表时会产生 `GP18` 命名空间查找错误，因此在 `ACPI → Delete` 中按 `SSDT`、`OemTableId=CB-01   ` 和长度 `153` 精确删除它。

### 6. 保留非重复的 OEM PCIe 电源方法

加载原始 DSDT 与全部 OEM SSDT 的 ACPICA `acpiexec -l` 检查显示，`ssdt15.dat`（长度 `0x1044`）重复定义了 `\_SB.PCI0.GPP6._S0W`、`_PRW`、`GPP6.WLAN.PCIC`、`GPP6.WLAN._S0W`，并与 DSDT 重复定义 `GPP7.DEV0._RMV`。删除 `ssdt5.dat` 后仍能稳定复现这些 `AE_ALREADY_EXISTS`。

配置按表头和长度删除原始 `ssdt15.dat`，再加载从该表派生的 `SSDT-PCIPWR.aml`。派生表移除了重复的 GPP6 对象、WLAN PCI 配置区和 GPP7.DEV0._RMV，同时保留 GPP1、GPP2、GPP5、GPP7 的电源/唤醒方法，以及 GPP6 中没有冲突的 `QDSW`、`RTKW` 和 WLAN 辅助方法。原始 `ssdt13.dat` 继续提供 GPP6 WLAN 的基础电源对象。联合加载 DSDT、其余 OEM 表和四张自写 AML 后不再报告 `AE_ALREADY_EXISTS` 或 `AE_NOT_FOUND`。

在 `ACPI → Delete` 中按 `SSDT`、`OemTableId=CB-01   `、长度 `4164` 精确删除。实机测试若有 GPP5/GPP7 电源或有线网卡异常，先禁用 `SSDT-PCIPWR.aml` 做对照，保留原始表的整表恢复方案。

### 7. USB 供电：`SSDT-USBX`

提供 `kUSBSleepPowerSupply`、`kUSBSleepPortCurrentLimit`、`kUSBWakePowerSupply`、`kUSBWakePortCurrentLimit`，避免 USB 设备在 Recovery 中因供电属性缺失被限制。USB 端口映射留到 Recovery 稳定后按实际控制器再做。

## 实际加载的 ACPI 项

| 顺序 | 文件/补丁 | 作用 |
| --- | --- | --- |
| 1 | `SSDT-CPUR.aml` | 16 个逻辑处理器映射 |
| 2 | `SSDT-USBX.aml` | USB 供电属性 |
| 3 | `SSDT-XOSI.aml` | Windows `_OSI` 兼容层 |
| 4 | `SSDT-PCIPWR.aml` | 保留非重复的 OEM PCIe 电源/唤醒方法 |
| Patch | DSDT `_OSI` → `XOSI` | 仅改 DSDT，让触摸板和 I2C 控制器启用 |

未加载：`SSDT-EC`、`SSDT-GPIO`、HPET/RTC/TIMR rename、参考仓库中的 `SSDT-ALIB` / `SSDT-USB-Reset` 等机型专用补丁。删除：原始 `ssdt5.dat`（失效的 `GP18.SATA` scope） 和 `ssdt15.dat`（重复的 GPP6/GPP7 对象）。
