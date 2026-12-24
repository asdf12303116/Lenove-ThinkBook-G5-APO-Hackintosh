# 实机 Bring-up 记录

只记录脱敏后的现象和结论；原始照片、OpenCore 日志、SysReport 留在本地。

| 日期 | 提交 | 改动（一次只改一个变量） | 结果 | 结论/下一步 |
| --- | --- | --- | --- | --- |
| 2026-12-24 | `96ebf1c` | 默认：SSDT-PCIPWR；GOP：1024x768；XHCI：PhxXhciKick | 三种都停在同一启动阶段，Recovery 未进入 | Kick 周期日志出现但照片未见 target，仍需确认控制器是否匹配 |
| 2026-12-24 | `41f7a41`（测试记录；镜像本地） | NoI2C：只禁用 5 个 VoodooI2C 栈项目，保留 PS/2 键盘、ACPI 与其余配置 | 仍停滞；触摸板栈输出消失，PS/2 键盘已发布 | I2C 不是唯一阻塞点；继续查 Recovery 根镜像枚举/读取和后续内核等待 |
| 2026-12-24 | 本地镜像，尚未实测 | Wujie：基线 EFI 单独增加 `WujieXhciIntx.kext` 和 `wujiexhci=1` | IMG 静态校验通过 | 先保持当前 USB 口只换 IMG；无变化时再单独对照原生 USB-A 口 |
| 2026-12-24 | 本地镜像，尚未实测 | Wujie-NoPS2：在 Wujie 基线上禁用 PS/2 控制器及键盘插件 | IMG 静态校验通过 | 仅用于判断 PS/2 内核驱动是否影响启动；Recovery 阶段需 USB 键盘输入 |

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

## NoI2C 实测结果与下一步

默认、GOP 和 XHCI 三组都停在相近阶段。`build/OpenCore-NoI2C.img` 用于检查停滞是否与 I2C 触摸板启动栈相关。镜像 SHA256 为 `927e0d55580306aaeba259259ca117d150d28c025957a8e3d68bf392169f99f6`。它基于当时的 `build/EFI`，仅将 `VoodooI2CServices`、`VoodooGPIO`、I2C 内嵌 `VoodooInput`、`VoodooI2C` 和 `VoodooI2CHID` 的 `Enabled` 设为 `False`；PS/2 控制器与键盘、ACPI Add 项及其余 Kernel Add 项均与基线一致。实机 Recovery 不包含在 IMG，仍从 Ventoy exFAT 数据分区的 `com.apple.recovery.boot/` 读取。

本次实机启动确认 NoI2C 镜像生效：照片里没有 VoodooI2C、VoodooGPIO 或 SYNA2BA6 初始化，PS/2 控制器和键盘均已发布，屏幕仍持续显示 verbose。NVMe 报告成功初始化，APFS 模块开始启动，但画面没有 `BSD root`、`validate_root_image` 或根镜像认证记录，仍停在 Recovery 根镜像关联日志之前。禁用 I2C 没有改变停滞结果，因此触摸板栈不是唯一阻塞点。

随后照片又显示 `VoodooGPIO` 注册 GPIO pin 8、SYNA2BA6 进入 Precision Touchpad Mode，说明这次启动的 I2C 栈处于启用状态。日志发布了 `ApplePS2Keyboard` consumer，但用户报告 Caps Lock 和 Num Lock 无响应；consumer 发布只能证明服务已注册，不能证明按键事件已正常传递。当前照片可见范围未见 `WujieXhciIntx loaded (boot-arg 1)`。该字符串存在于参考 kext 二进制中，故本次是否使用并成功加载 Wujie IMG 尚无法确认；先核对启动镜像或补拍含该行的内核 kext 日志，再判断 Wujie 对照结果。锁定灯无反应也不能单独证明整机死锁。

目前有屏幕输出且已到 APFS 初始化阶段，照片本身没有显示 GPU panic 或 GPU 接管日志。Recovery 内核集合不含 PhxBringup/PhxAccel，因此 nullarc 暂不参与本轮。下一步测试本机 `build/OpenCore-Wujie.img`，先保持当前 USB 口、Ventoy 版本和 BaseSystem/chunklist 路径不变，只替换 IMG。此镜像基于常规 EFI，只增加 Wujie kext 与对应启动参数，没有把 Recovery 打进 IMG。录像检查 kext 启动信息、`BSD root`、`validate_root_image` 和 `root image authenticated`。若仍没有 `BSD root`，继续用同一 IMG 单独对照原生 USB-A 口；若已出现 `BSD root` 但认证或挂载失败，再按日志阶段定位。

确认 Wujie 日志出现并仍停滞后，再用 `build/OpenCore-Wujie-NoPS2.img` 对照。该镜像只在 Wujie 基线上禁用 `VoodooPS2Controller.kext` 与 `VoodooPS2Keyboard.kext`，保留 Picker 的 `Ps2KeyboardDxe.efi`，因此可以用内置键盘选择 Recovery；进入 macOS 后内置键盘不可用，观察 GUI 输入需要 USB 键盘。
