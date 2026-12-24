# 实机 Bring-up 记录

只记录脱敏后的现象和结论；原始照片、OpenCore 日志、SysReport 留在本地。

| 日期 | 提交 | 改动（一次只改一个变量） | 结果 | 结论/下一步 |
| --- | --- | --- | --- | --- |
| 待测试 | `recovery-v0.1` 候选 | 初始配置 | 未实机验证 | 按 [05-testing.md](05-testing.md) 执行 Gate 1–4 |

## 记录模板

```text
日期：
提交：
U 盘/Recovery 版本：
改动：
最后屏幕内容：
日志位置（本地）：
Gate 结果：1 / 2 / 3 / 4
下一步：
```

## 照片诊断

两张照片对应的最新启动输出没有 panic 或根设备等待。第二张照片唯一明确的 ACPI 错误是 `\_SB.PCI0.GPP6._S0W` 的 `AE_ALREADY_EXISTS`。第一张照片中 NVMe 已完成初始化，APFS 模块已加载，VoodooGPIOAMD 已注册 GPIO IRQ 8，Synaptics 触摸板也完成 reset 并进入 Precision Touchpad Mode。最后一行是 ApplePS2Controller 发布触摸板 HID consumer，只能说明屏幕停在这段 verbose 输出，不能单凭它证明触摸板驱动导致死机。

原始 DSDT 与 OEM SSDT 联合加载确认重复对象来自 `ssdt15.dat`，同时还包括 `GPP6._PRW`、`GPP6.WLAN.PCIC`、`GPP6.WLAN._S0W` 和 `GPP7.DEV0._RMV`。新配置按表头和长度精确删除 `ssdt15.dat`，并继续删除无效的 `ssdt5.dat`。ACPICA 联合加载不再报告 `AE_ALREADY_EXISTS` 或 `AE_NOT_FOUND`。新镜像仍需实机复测。如果画面仍停在同一行，下一轮应把它视为图形界面切换或输入栈变量，单独测试禁用 VoodooI2C 的对照 EFI，再决定是否接入 nullarc GPU 方案。
