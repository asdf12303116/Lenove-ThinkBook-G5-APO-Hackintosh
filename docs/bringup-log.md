# 实机 Bring-up 记录

只记录脱敏后的现象和结论；原始照片、OpenCore 日志、SysReport 留在本地。

| 日期 | 提交 | 改动（一次只改一个变量） | 结果 | 结论/下一步 |
| --- | --- | --- | --- | --- |
| 2026-12-24 | `96ebf1c` | 默认：SSDT-PCIPWR；GOP：1024x768；XHCI：PhxXhciKick | 三种都停在同一启动阶段，Recovery 未进入 | Kick 周期日志出现但照片未见 target，仍需确认控制器是否匹配 |
| 2026-12-24 | 未提交（本地镜像） | NoI2C：只禁用 5 个 VoodooI2C 栈项目，保留 PS/2 键盘、ACPI 与其余配置 | 静态验证通过；尚未实机测试 | 下次优先测试此镜像，确认触摸板初始化是否挡住 Recovery 启动 |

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

2026-12-24 的默认两张照片、GOP 与 XHCI 对照都没有进入 Recovery。日志已越过 ACPI 表加载与 16 个逻辑 CPU 枚举；可见 NVMe “Successfully initialized” 和 APFS 模块加载，随后 GPIO IRQ 8 注册成功、SYNA2BA6 触摸板进入 Precision Touchpad Mode。最后一条与启动设备有关的日志是 ApplePS2Controller 发布触摸板 HID consumer；XHCI 对照之后只有周期性 Kick 日志。新画面中的 ACPI 列表包含 SSDT-PCIPWR，未显示先前的重复定义错误。照片里没有 panic、`BSD root`、`root image authenticated` 或 `IOConsoleUsers`。因此目前能定位到内核设备初始化之后、恢复根卷挂载或图形登录阶段之前，但还不能仅凭静态照片区分内核等待、根镜像 I/O 与屏幕输出停滞。

本地 `BaseSystem.dmg`（26.6.2，25G83）已通过配套 chunklist 校验。测试时固定 USB 接口和 exFAT 根目录的 `com.apple.recovery.boot/`，逐次从 Ventoy 启动下列 EFI 镜像。每个对照都从同一基线生成，复用原 SMBIOS。

| 本地镜像 | 相对基线的变化 | 记录内容 |
| --- | --- | --- |
| `OpenCore-EFI.img` | 当前 ACPI 优化，删除 ssdt5、ssdt15 并加入 `SSDT-PCIPWR.aml` | 检查 `_S0W` 是否消失，能否进入恢复实用工具 |
| `OpenCore-GOP.img` | 仅将 `UEFI → Output → Resolution` 从 `Max` 改为 `1024x768` | 观察 Picker 与日志字号。若模式未切换，此轮无法排除显示问题 |
| `OpenCore-XHCI.img` | 从基线单独追加 `PhxXhciKick.kext`，分辨率为 `Max` | 记录 `PhxXhciKick loaded`、`target` 日志和根镜像读取进度 |

从选择 Recovery 开始录像并记录等待时长、是否黑屏或重启。特别记录 `BSD root`、`validate_root_image`、`root image authenticated`、`Still waiting for root device` 和 `IOConsoleUsers` 附近的输出。当前照片中没有这些标志，根镜像挂载阶段尚不能定论。

XHCI 照片反复打印 `PhxXhciKick: up=49ms p=100us`，确认 kext 周期逻辑在运行。照片没有清晰显示 `target` 控制器匹配日志，不能确认 USB 控制器已被补丁接管。小新和同方将该驱动用于已安装系统的 USB 输入延迟修复，Lecoo 对 `validate_root_image` 的处理则使用了不同的 `WujieXhciIntx`。这次 XHCI 对照仍停在与默认相同的位置，尚未证明 Recovery 根镜像读盘得到改善。[小新 EFI](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c0b81c2d10627d41cfab9aac34152242/EFI/OC) · [同方说明](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/tree/6758dda) · [Lecoo 说明](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh)

## 下一轮：隔离 I2C 触摸板启动栈

默认、GOP 和 XHCI 三组都停在相同阶段，而现有最后日志触及 SYNA2BA6 与 ApplePS2Controller 触摸板发布。下一轮用 `build/OpenCore-NoI2C.img` 做单变量对照。镜像 SHA256 为 `927e0d55580306aaeba259259ca117d150d28c025957a8e3d68bf392169f99f6`。它基于当前 `build/EFI`，仅将 `VoodooI2CServices`、`VoodooGPIO`、I2C 内嵌 `VoodooInput`、`VoodooI2C` 和 `VoodooI2CHID` 的 `Enabled` 设为 `False`；PS/2 控制器与键盘、ACPI Add 项及其余 Kernel Add 项均与基线一致。实机 Recovery 不包含在 IMG，仍从 Ventoy exFAT 数据分区的 `com.apple.recovery.boot/` 读取。

启动时固定 Ventoy 版本、USB 接口、Recovery 目录与启动选择，只替换 EFI IMG。触摸板不可用属于本轮预期。若进入 Recovery，说明 I2C 栈参与了停滞，后续再逐项恢复驱动定位责任项；若仍停滞，优先比较最后日志是否越过触摸板发布，并保留根镜像 I/O、显示输出等方向。录像记录选择 Recovery 后的等待时长与完整末尾日志，重点标记 `BSD root`、`validate_root_image`、`root image authenticated`、`Still waiting for root device`、`IOConsoleUsers` 和是否重启。
