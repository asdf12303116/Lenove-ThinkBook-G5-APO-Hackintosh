# 实机 Bring-up 记录

只记录脱敏后的现象和结论；原始照片、OpenCore 日志、SysReport 留在本地。

| 日期 | 提交 | 改动（一次只改一个变量） | 结果 | 结论/下一步 |
| --- | --- | --- | --- | --- |
| 已实测 | `1a99864` | 跳过 ssdt5 | Picker 能选择 Recovery，停在内核日志 | Gate 2 待通过 |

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

## Recovery 停滞与固件显示对照

照片中可见 `_S0W` 重名，完整路径由本机原始表联合加载确定。其后仍有 NVMe 初始化成功、APFS 模块加载、GPIO IRQ 8 注册和 SYNA2BA6 进入精密触摸板模式的输出。最后一行是 ApplePS2Controller 发布触摸板 HID consumer。照片未显示 panic、根镜像认证完成或图形驱动接管的证据。

本地 `BaseSystem.dmg`（26.6.2，25G83）已通过配套 chunklist 校验。测试时固定 USB 接口和 exFAT 根目录的 `com.apple.recovery.boot/`，逐次从 Ventoy 启动下列 EFI 镜像。每个对照都从同一基线生成，复用原 SMBIOS。

| 本地镜像 | 相对基线的变化 | 记录内容 |
| --- | --- | --- |
| `OpenCore-EFI.img` | 当前 ACPI 优化，删除 ssdt5、ssdt15 并加入 `SSDT-PCIPWR.aml` | 检查 `_S0W` 是否消失，能否进入恢复实用工具 |
| `OpenCore-GOP.img` | 仅将 `UEFI → Output → Resolution` 从 `Max` 改为 `1024x768` | 观察 Picker 与日志字号。若模式未切换，此轮无法排除显示问题 |
| `OpenCore-XHCI.img` | 从基线单独追加 `PhxXhciKick.kext`，分辨率为 `Max` | 记录 `PhxXhciKick loaded`、`target` 日志和根镜像读取进度 |

基线沿用 [固件显示路径](07-nullarc.md)。从选择 Recovery 开始录像，若画面停住，记录等待时长、是否黑屏或重启，以及 `BSD root`、`validate_root_image`、`root image authenticated`、`Still waiting for root device` 和 `IOConsoleUsers` 附近的输出。没有打印某行时，具体阶段仍待确认。

XHCI 对照使用小新提交 `0622d824` 的 `EFI/OC/Kexts/PhxXhciKick.kext` 及对应 `Kernel → Add` 条目，整个扩展与同方提交 `6758dda` 中的副本逐文件一致。Lecoo 记录过 USB 读盘停在 `validate_root_image` 的案例，采用的是另一款 `WujieXhciIntx`。本机尚待验证 USB 中断是否影响启动。[小新 EFI](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c0b81c2d10627d41cfab9aac34152242/EFI/OC) · [同方说明](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/tree/6758dda) · [Lecoo 说明](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh)
