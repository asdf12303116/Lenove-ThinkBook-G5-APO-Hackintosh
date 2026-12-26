# 实机 Bring-up 记录

只记录脱敏后的现象和结论；原始照片、OpenCore 日志、SysReport 留在本地。

## 2026-12-25 三张 SSDT 配置从 Recovery 启动到桌面

Recovery 使用 macOS 26.6.2（25G83，Darwin 25.6.0），三张 SSDT 配置已完成安装。之后已将已验证 EFI 安装到内置 ESP，并从内置硬盘独立启动进入桌面。Ventoy 保留为回退启动介质。

- 配置仅启用 `SSDT-CPUR`、`SSDT-EC-USBX`、`SSDT-XOSI`。保留全部 OEM 表，唯一改名限定在 DSDT。详见 [ACPI 依据](02-acpi.md)。
- 完整静态验证 `./tools/validate.sh` 通过。脚本自动使用 `.cache/tools/iasl` 编译 ACPI，模板和个人配置均通过 `ocvalidate 1.0.8`，配置引用及模板脱敏检查通过。应用改名的 DSDT 副本与 27 张 OEM SSDT、3 张附加表联合加载，复现原厂 1 处缺失引用和 5 处重名，未增加诊断。已模拟 EC 与 USBX 状态、XOSI 查询、触摸板候选和 HPET 分支。
- 本地 GPT/FAT16 镜像 SHA256 为 `b9d20ea6bb5d0e5f90a51067875d4a375956de508ddb76c0b6228107145818ed`。读回的 85 个文件与个人 EFI 一致，模板、个人配置和镜像内配置均通过 `ocvalidate`。
- **已完成初始化并进入桌面**。首次进入国家与地区选择页面时键盘和触摸板无响应，重启一次后恢复。原因和后续冷启动稳定性待验证。

### 安装后桌面实测

| 项目 | 本次启动的只读检查结果 |
| --- | --- |
| 系统 | `sw_vers` 显示 macOS 26.7.5（25G450），`uname -r` 为 25.6.0。识别 8 核 16 线程 |
| 显示 | AMD `1002:15BF`，2560×1600，`IONDRVFramebuffer`。系统报告 15 MB，未加载专用显卡驱动，未报告 Metal 支持 |
| ACPI | 原生 `EC0` 下有 `AppleACPIEC`，兼容节点 `EC` 独立存在。`USBX` 已枚举，原生 `HPET` 下有 `AppleHPET` |
| 输入 | `ApplePS2Keyboard` 已绑定。触摸板为 `I2CA.TPD7`（`SYNA2BA6`，地址 `0x2C`），VoodooI2C 报告 GPIO 中断模式、引脚 8 |
| 网络 | 默认接口为以太网 `en0`，链路为 1000baseT 全双工，SSH 可用 |
| 修改 EFI 前状态 | Lilu 1.7.2、AMFIPass 1.4.1 已加载，SIP 和 Authenticated Root 均报告 disabled。系统已有 AuxKC，尚未加载 PhxBringup、PhxAccel 或 NMTrust |
| 内置硬盘 EFI | `disk0s1` 为 200 MiB FAT32。安装前剩余约 128 MiB，安装后剩余约 123 MiB。原 EFI 151 个文件已备份并校验，OpenCore 85 个文件及其余 150 个原有文件校验通过，已确认从内置硬盘独立启动 |
| 无线网络 | 机器 EFI 中的 AirportMtkWlan 2.4.7 已加载，Wi-Fi `en1` 活动并作为默认路由。当前 SSH 连接由 Wi-Fi 提供。该 Kext 已于 2026-12-25 同步到 daily 模板 |

[检查命令与后续部署](07-nullarc.md)

### nullarc v0.13.0 EFI 试验

| 项目 | 结果 |
| --- | --- |
| Release tarball | SHA256 `2edd2c41a21f4ede7ccfa0ce12e14f735661c5622ff5ccec719d6e200b56b60f` |
| GPU PCI 匹配 | PhxBringup 与 PhxAccel 均包含 `1002:15BF` |
| EFI 配置 | 加入 NMTrust、PhxBringup；禁用 AMFIPass，移除 AMFI bypass 参数；加入 `phx780m=1 phx_uma_vram=2` |
| CPU 名称 | 重启后 `system_profiler` 和 `sysctl` 均显示 AMD Ryzen 7 7840H with Radeon 780M Graphics |
| Wi-Fi | 保留 AirportMtkWlan 2.4.7 及原配置 |
| 验证 | macOS OpenCore 1.0.8 `ocvalidate` 无问题；NMTrust 和 PhxBringup 原始签名验证通过，二进制哈希与发布清单一致 |
| 状态 | PhxAccel 0.3 已加载，`phx-startup=1`，待同步系统 AuxKC 并部署 V2 启动任务 |

重启后 `system_profiler SPHardwareDataType` 与 `sysctl machdep.cpu.brand_string` 均显示 `AMD Ryzen 7 7840H with Radeon 780M Graphics`。`kmutil showloaded` 显示 NMTrust 1.0.0、PhxBringup 1.0.0 已加载；`ioreg` 报告 `phx-build=36` 和 `phx-stage=V2`。该轮重启时系统侧 PhxAccel 尚未安装，显示仍由固件 framebuffer 驱动。

首次系统安装使用 `tools/nullarc-ctl.sh` 的组件安装流程。后续安装与诊断统一使用 `~/gpu/tools/nullarc-ctl`。原完整 EFI 已移入 `~/gpu/backups/`。

v0.13.0 控制脚本在目标机的安装前 `audit --json` 返回 `ok: true`，未发现既有 nullarc 组件，AuxKC 有 3 个第三方项目。以完整 release 目录运行 `install --dry-run` 成功，生成 nvrm-conf、nvmtl、nmtrust-list、phxaccel、daemons、phxbringup-efi 和 nmtrust-efi 计划，输出确认 0 次文件改动。

截至 2026-12-25，内置 EFI 候选版本为 Lilu 1.7.2、VirtualSMC 1.3.8、RestrictEvents 1.1.6、ForgedInvariant 1.5.0、VoodooPS2 2.3.7、VoodooI2C 2.9.1、RealtekRTL8111 3.0.0 和 AirportMtkWlan 2.4.7。上述均与当前官方稳定版相同。Lilu 1.7.3 只有主分支 changelog 条目，官方 Releases 暂无正式包；本轮按用户决定使用现有 1.7.2 继续部署。

系统侧安装首次因 `NMTrustList` 生成阶段找不到 `PhxGPU/nvmtl/libvulkan.1.4.362.dylib` 而失败，控制器自动回滚 `nvrm-conf` 和 `nvmtl`。核对发现发布包包含该文件，但控制器只部署 `NVMTLDriver.bundle` 和 `libphxvcnvt.dylib`。先将发布包完整 `PhxGPU` 树放到系统目标位置，再重跑 `nvrm-conf,nvmtl,nmtrust-list,phxaccel` 成功。最终 `audit --json` 返回 `ok: true`，NMTrustList 没有 missing、stale 或 unreadable 项，列出 9 个映像、7 个唯一 CDHash。AuxKC 共 5 项，包含 PhxAccel 0.3、NMTrustList 1.0.0，原先 3 个项目均保留。

2026-12-25 系统组件安装后重启，NMTrust 和 PhxBringup 已加载，Radeon 780M 显示 4 GB，内屏 2560×1600。`phx-startup=1` 仅有服务位，未见 `nmxgpu-claimed`，PhxAccel 未加载，Metal 待验证。

首次 `tools/nullarc-ctl doctor` 报告 4 项通过、2 项警告、6 项失败。旧 `audit` 仅核对了 9 个映像，遗漏了 AirNIR 哈希。

兼容包 `install --apply` 更新了系统文件，在 `kmutil create` 拒绝 `--aux-path` 时中断。随后 `doctor` 报告 6 项通过、3 项警告、3 项失败，磁盘清单 8/8 匹配，nvrm610.conf 链接正常。`kmutil showloaded` 已列出 PhxAccel 0.3，仍缺 SMCPhxSensor、启动配置及四个 daemon，GPU 尚未 claim。

目标机已修复 `nullarc-ctl` 的重建参数。临时副本实测保留全部 5 个 kext，读回 AuxKC 内嵌的 `NMTrustCDHashes` 从 7 个增至 8 个，仅增加 AirNIR。模拟构建失败后旧集合内容一致。系统 AuxKC 和运行时仍为 7 个，待管理员执行 `trust-sync --apply`。[部署说明](07-nullarc.md)

重启 panic 的调用栈指向 `AirportMtkBtFw` 2.4.7 的 `free()` 和 `btFwLogAppend`。内置 EFI 已禁用 `AirportMtkBtFw.kext` 和 `AirportMtkBtPatcher.kext`，保留 `AirportMtkWlan.kext`。`plutil -lint` 和 OpenCore 1.0.8 的 `ocvalidate` 通过，后续重启已确认蓝牙禁用配置稳定。

2026-12-25 最终桌面验证通过。`sudo ./tools/nullarc-ctl doctor` 返回 HEALTHY，10 项 PASS、2 项 WARN、0 项 FAIL。`kmutil showloaded` 同时列出 PhxBringup 1.0.0、PhxAccel 0.3、SMCPhxSensor 1.2.1 和 NMTrust 1.0.0。IORegistry 报告 `phx-startup=31`、`phx-boot-state=2`，`sysctl debug.nmtrust_hashes` 为 8，Radeon 780M 显示 4 GB、2560×1600。两个 WARN 是未提供 `debug.phxfb_zc_faults` 和未 staging VCN firmware，不影响本次 claim 与桌面使用。当前蓝牙仍按计划禁用，AirportMtkWlan 保留。

## 历史测试与实验镜像

| 日期 | 提交 | 改动 | 结果 | 当时的判断 |
| --- | --- | --- | --- | --- |
| 2026-12-24 | `96ebf1c` | 默认：SSDT-PCIPWR；GOP：1024x768；XHCI：PhxXhciKick | 三种都停在同一启动阶段，Recovery 未进入 | Kick 周期日志出现但照片未见 target，仍需确认控制器是否匹配 |
| 2026-12-24 | `41f7a41`（测试记录；镜像本地） | NoI2C：只禁用 5 个 VoodooI2C 栈项目，保留 PS/2 键盘、ACPI 与其余配置 | 仍停滞；触摸板栈输出消失，PS/2 键盘已发布 | I2C 不是唯一阻塞点；继续查 Recovery 根镜像枚举/读取和后续内核等待 |
| 2026-12-24 | 本地镜像，旧 ACPI 配置 | Wujie：旧基线 EFI 单独增加 `WujieXhciIntx.kext` 和 `wujiexhci=1` | 实测无效，Recovery 停滞未改善 | 该结果只适用于旧 ACPI 配置；当前三 SSDT 配置未测试 Wujie，也暂不需要 USB reset 试验 |
| 2026-12-24 | 本地镜像，尚未实测 | Wujie-NoPS2：在 Wujie 基线上禁用 PS/2 控制器及键盘插件 | IMG 静态校验通过 | 仅用于判断 PS/2 内核驱动是否影响启动；Recovery 阶段需 USB 键盘输入 |
| 2026-12-24 | 本地镜像，尚未实测 | Recovery-NoHalt：只移除 `debug=0x100` | IMG 静态校验通过 | 判断 panic 停屏是否被看成无输出卡住 |
| 2026-12-24 | 小新参考对照，尚未实测 | Xiaoxin-REC：采用 Lenovo XiaoXin Pro 14 AHP9 的 Kernel/kext 配置，禁用 `PhxBringup`，使用本机 ACPI/SMBIOS，补入 ExFatDxe | 首版因 `ScanPolicy=257` 无启动项；已修正为 `ScanPolicy=0`，静态校验通过 | 测试同为 780M 的参考配置能否进入 Recovery |
| 2026-12-25 | 本地镜像，尚未实测 | Firebat USB Reset：只增加 `SSDT-USB-Reset.aml`，Darwin 下隐藏本机 `XHC1.RHUB` | AML 编译、ACPICA namespace 加载、`ocvalidate` 均通过；IMG SHA256 `9fb08481e327b19e70f31234849cca27519899d743c9c2367ddc54b6264f6cad` | 仅为旧版实验，现已移除 |

## 记录模板

```text
日期：
提交：
U 盘/Recovery 版本：26.6.2 (25G83) / Darwin 25.6.0
改动：
最后屏幕内容：
日志位置（本地）：
Gate 结果：1 / 2 / 3 / 4
下一步：
```

## 旧版 Recovery 停滞与固件显示对照

现有照片能确认启动链经过以下阶段，但无法从静态照片确认代码实际停住的位置。最后一条可见输出只是屏幕上最后显示的日志，不等于发生阻塞的代码位置。

| 启动阶段 | 照片中的证据 | 判定 |
| --- | --- | --- |
| Ventoy / OpenCore Picker | 已选择 Recovery 并进入内核 verbose | 已通过 |
| Recovery boot.efi / 内核交接 | 出现内核日志、DSMOS 与系统 kext 启动信息 | 已通过，Recovery 内核已运行 |
| ACPI / CPU 初始化 | 30 张 ACPI 表加载成功，16 个逻辑 CPU 枚举 | 已通过 |
| PCI / 内置 NVMe / APFS 内核模块 | PCI 枚举结束，NVMe 报告初始化成功，APFS 模块开始启动 | 已看到这些初始化输出 |
| 输入设备 kext 发布 | ApplePS2Keyboard 发布；后续照片还有 VoodooGPIO IRQ 8、SYNA2BA6 Precision Touchpad | 已发布服务，按键事件是否可用未证实 |
| Recovery 根设备挂载 | 当前照片未显示 `BSD root`、`validate_root_image`、`root image authenticated` | 未确认是否到达或是否停在此阶段 |
| Recovery 用户界面 | 未见 `IOConsoleUsers` 或恢复实用工具画面 | 尚未确认 |

当前能确定的是启动已进入 macOS 内核并完成部分设备初始化，最后可见输出在 IOKit 输入设备发布附近。没有根设备或用户界面标志，只能说明照片没有捕捉到这些行，不能据此断言根镜像读取是卡点。

## 旧版日志采集与镜像对照

当时准备的 `build/OpenCore-Recovery-NoHalt.img` 只从旧版 `build/EFI` 的 boot-args 移除 `debug=0x100`，保留 `-v keepsyms=1`、AppleDebug、ApplePanic、OpenCore `Target=67` 和其他设置。移除这个 panic 调试位用于检查 panic 是否停屏伪装成卡住。IMG SHA256：`c94f7d4a4cb3b590130a5a933d8bbe49d3e8f0b788d597fabc580d1237a6be92`。镜像已读回验证，配置只差这一项，`ocvalidate` 通过，无第三方 GPU kext。

每轮记录 IMG 文件名和 SHA256、Ventoy 版本、USB 口、Recovery 目录、选择菜单时刻、最后动态更新的行与等待时间。用连续视频覆盖选中 Recovery 到机器重启或结束等待。每隔约 30 秒拍摄全屏并记录键盘灯、风扇/电源状态。锁灯无响应只表示没有观察到键盘指示灯变化，不作为整机死锁判据。

判读以日志阶段为准。出现自动重启时检查 ESP 根目录的 Apple panic 文件，并保存 `EFI/APPLE/LOGS` 中 boot.efi 记录和 EFI 根目录 `opencore-*.txt`。`BSD root` 表示内核已命名启动根设备，`validate_root_image` 表示开始验证根镜像，`root image authenticated` 表示认证通过，`IOConsoleUsers` 表示进入图形控制台用户阶段。某标志没有出现在照片里只记为“未采集到”，不能记成“卡在该阶段”。

若 NoHalt 轮次出现 panic 重启或生成 panic 文件，按 panic 字符串、回溯和相关 kext 处理。若没有 panic 且屏幕日志仍推进，记录推进到的下一标志。若画面静止且无 panic 文件，现有软件日志仍无法区分内核死循环、设备等待和日志/显示不刷新；需要外接 USB 键盘输入响应、外接显示状态或串口/调试器等独立观测。当前 EFI 没有可用串口日志配置，单靠静态终帧不能再精确定位。

小新参考对照使用 `build/OpenCore-Xiaoxin-REC-NoGPU.img`，来源提交 `0622d824c0b81c2d10627d41cfab9aac34152242`。最终镜像 SHA256：`08043b1425e78c7af550fc2531f1a8eaa9c439179b2655db20904403a0df3b66`。首版沿用小新 `ScanPolicy=257`，在当前 Ventoy 外置 Recovery 布局下导致 OpenCore 报 `System has no boot entries`；修正版改用本仓库已验证的 `ScanPolicy=0`、`HideAuxiliary=false` 和外部 Picker 设置。最终镜像进一步物理移除了 `PhxBringup.kext` 及其 Kernel Add 条目，避免因错误选择旧 IMG 继续加载 GPU kext。它保留小新参考的其余 Kernel/kext 配置，但没有直接使用小新 8745H 专用 ACPI，改用本机当时的 `SSDT-CPUR`、`SSDT-USBX`、`SSDT-XOSI`、`SSDT-PCIPWR` 及本机 SMBIOS；`DeviceProperties → Add` 为空，boot-args 移除 `phxdebug=1`，并加入 `ExFatDxe.efi` 读取 Ventoy exFAT Recovery。IMG 不包含 BaseSystem 或 chunklist，配置通过 `ocvalidate`。

本地 `BaseSystem.dmg`（26.6.2，25G83）已通过配套 chunklist 校验。当时的三个镜像均使用同一 Recovery 目录和 SMBIOS。

| 本地镜像 | 相对基线的变化 | 记录内容 |
| --- | --- | --- |
| `OpenCore-EFI.img`（旧版） | 删除 ssdt5、ssdt15 并加入 `SSDT-PCIPWR.aml` | 检查 `_S0W` 是否消失，能否进入恢复实用工具 |
| `OpenCore-GOP.img` | 仅将 `UEFI → Output → Resolution` 从 `Max` 改为 `1024x768` | 观察 Picker 与日志字号。若模式未切换，此轮无法排除显示问题 |
| `OpenCore-XHCI.img` | 从基线单独追加 `PhxXhciKick.kext`，分辨率为 `Max` | 记录 `PhxXhciKick loaded`、`target` 日志和根镜像读取进度 |

从选择 Recovery 开始录像并记录等待时长、是否黑屏或重启。特别记录 `BSD root`、`validate_root_image`、`root image authenticated`、`Still waiting for root device` 和 `IOConsoleUsers` 附近的输出。当前照片中没有这些标志，根镜像挂载阶段尚不能定论。

XHCI 照片反复打印 `PhxXhciKick: up=49ms p=100us`，确认 kext 周期逻辑在运行。照片没有清晰显示 `target` 控制器匹配日志，不能确认 USB 控制器已被补丁接管。小新和同方将该驱动用于已安装系统的 USB 输入延迟修复，Lecoo 对 `validate_root_image` 的处理则使用了不同的 `WujieXhciIntx`。这次 XHCI 对照仍停在与默认相同的位置，尚未证明 Recovery 根镜像读盘得到改善。[小新 EFI](https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh/tree/0622d824c0b81c2d10627d41cfab9aac34152242/EFI/OC) · [同方说明](https://github.com/kevin8717/TongFang-7840HS-Hackintosh/tree/6758dda) · [Lecoo 说明](https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh)

## 旧版 NoI2C 实测结果

默认、GOP 和 XHCI 三组都停在相近阶段。`build/OpenCore-NoI2C.img` 用于检查停滞是否与 I2C 触摸板启动栈相关。镜像 SHA256 为 `927e0d55580306aaeba259259ca117d150d28c025957a8e3d68bf392169f99f6`。它基于当时的 `build/EFI`，仅将 `VoodooI2CServices`、`VoodooGPIO`、I2C 内嵌 `VoodooInput`、`VoodooI2C` 和 `VoodooI2CHID` 的 `Enabled` 设为 `False`；PS/2 控制器与键盘、ACPI Add 项及其余 Kernel Add 项均与基线一致。实机 Recovery 不包含在 IMG，仍从 Ventoy exFAT 数据分区的 `com.apple.recovery.boot/` 读取。

NoI2C 实测照片里没有 VoodooI2C、VoodooGPIO 或 SYNA2BA6 初始化，PS/2 控制器和键盘均有发布输出，之后未见进到 Recovery UI。该对照证明照片所示启动中 I2C 项已关闭，但因为没有更完整的内核运行跟踪，不能据此确认停滞发生于根镜像读取。

随后照片又显示 `VoodooGPIO` 注册 GPIO pin 8、SYNA2BA6 进入 Precision Touchpad Mode，说明这次启动的 I2C 栈处于启用状态。日志发布了 `ApplePS2Keyboard` consumer，但用户报告 Caps Lock 和 Num Lock 无响应；consumer 发布只能证明服务已注册，不能证明按键事件已正常传递。独立 Wujie 镜像的实测结论是无效，不能用其他启动照片中没有 `WujieXhciIntx loaded (boot-arg 1)` 来覆盖该结论。锁定灯无反应也不能单独证明整机死锁。

现有照片没有 GPU panic 或 GPU 接管证据，但也没有足够运行跟踪用来排除 GPU、USB、输入设备或内核其他等待。Recovery 内核集合不含 PhxBringup/PhxAccel，因此当前没有引入 nullarc。旧版 `build/OpenCore-Wujie-NoPS2.img` 在 Wujie 基线上禁用 PS/2 内核控制器与键盘插件，保留 Picker 的 `Ps2KeyboardDxe.efi`。未确认该镜像的实机结果。

## Firebat U6C USB Reset 历史实验（已移除）

[Firebat U6C EFI](https://github.com/luuumi-dev/firebat-u6c-hackintosh-efi) 使用 Ryzen 7 H 255、8 核 16 线程和 Radeon 780M。README 记载 `SSDT-USB-Reset.aml` 用于缓解 XHC1 内部摄像头造成的约 60 秒 `IOUSBHostInterface` 启动延迟。仓库标题仍写 Sonoma，README 正文描述 Tahoe，按其中的 EFI 内容和 Darwin 25 配置作为近似硬件参考。

下载并反汇编该仓库的原始 AML 后，确认它在 OSI Darwin 为真时让 `\_SB.PCI0.GP17.XHC1.RHUB._STA` 返回 0，其它系统返回 0x0F。它隐藏整个 XHC1 根集线器，包含该控制器下的内部摄像头和其它 USB 端口。SHA256 为 `6e019b51d620e5d817fd8e3ba35f81af68a76622d19b895b7d88f87d9e31d9d4`。本机原始 DSDT 在 `\_SB.PCI0.GP17.XHC1.RHUB.PRT1` 下有 `CAM1`/`ICAM`，且 RHUB 本身没有 `_STA`；因此同一 SSDT 路径在 ACPICA 中可加载且未产生重复对象错误。控制器下的物理 USB 端口分配仍需实机确认。

旧版 `build/OpenCore-XHC1-Reset.img` 仅额外启用该 SSDT，通过静态校验，未记录实机结果。当前模板已移除实验表和配置项，保留原生 XHC1 根集线器。

## 2026-12-25 目标机部署目录与 ESP 清理

- 备份：内置 ESP 全量（含个人 SMBIOS，仅本地）与仓库旧 EFI/配置保存到 `~/gpu/backups/pre-clean-20261225-175302/`；原 `~/gpu` 布局清单同目录保存。
- `~/gpu` 整理：建立 `tools/`（固定工具副本）、`release/`（仅官方发布物）、`staging/`（运行时唯一来源，含 9 个固件、`vcn_4_0_2.bin`、`phx_boot_bringup`、startup 脚本与配置）、`config/`、`deploy/`、`state/`、`logs/`；旧源树、手工 staging、旧 `tools` 符号链接、旧顶层 `fw`/`phxctl`、手工兼容包与 `usb-test/` 归档到 `~/gpu/archive/20261225-175302/`。`~/gpu/state/deployment.json` 记录版本、SHA256 与路径。
- ESP（挂载于 `/Volumes/ESP`）daily 配置清理：`csr-active-config` 由 `7f080000` 修正为 `03080000`；删除 disabled 的 `AMFIPass.kext`、`AirportMtkBtPatcher.kext`、`AirportMtkBtFw.kext` 配置项，并将对应 kext 及全部 `._*` 移到 `~/gpu/archive/esp-kexts-20261225-175302/`。`NMTrust`、`PhxBringup`、`SMCPhxSensor`、`AirportMtkWlan` 及顺序保留；`DeviceProperties` 保持空；个人 SMBIOS 原样保留；ESP 中旧个人配置备份移到 `~/gpu/archive/esp-oc-backup-configs-20261225-175302/`。`ocvalidate`（1.0.8）与 `plutil -lint` 修改前后均通过（`No issues found`）。
- 仓库模板拆分：`src/oc/config.plist`（daily，脱敏）+ `src/oc/config.recovery.plist`（Recovery）；`EFI/OC/config.plist` 为 daily 模板；`EFI/OC/Kexts/` 同步 daily 所需 `NMTrust`/`PhxBringup`/`SMCPhxSensor`/`AirportMtkWlan`，移除 `AMFIPass`；`tools/personalize.py --profile daily|recovery`、`tools/make_ventoy_img.py --profile`（默认 recovery）、`tools/build_efi.py` 与 `tools/validate.sh` 已适配。目录映射与待 root 步骤记录于 [部署目录](09-deployment.md)。
- 未完成（当前会话无免密 sudo）：将 `~/gpu/staging/` 同步到 `/Users/Shared/phx-v2`、补齐或配置 phase 脚本/VCN 资产、重启使 `csr-active-config=03080000` 生效并验证 `doctor`/Metal。

### 2026-12-25 重启后状态与 15bf DeviceProperties 准备

- 重启后确认 `nvram csr-active-config` 为 `%03%08%00%00`，`boot-args` 为清理后的参数；`kmutil showloaded` 包含 Lilu 1.7.2、NMTrust 1.0.0、SMCPhxSensor 1.2.1、AirportMtkWlan 2.4.7、PhxBringup 1.0.0、PhxAccel 0.3；`doctor` 返回 HEALTHY（9 PASS / 3 WARN / 0 FAIL，WARN 为无 sudo 的 seal 检查、未 staging VCN 与 fault sysctl）。
- 最新启动 `nullarc-boot.log` 显示 phase 2/3/4 按配置 disabled 并 `completed`；`/Users/Shared/phx-v2.backup-20261225-180142` 为同步前备份。
- Metal 仍为 0 个设备（`MTLCreateSystemDefaultDevice` nil），因为真实 Device ID 仍为 `0x15bf` 且 ESP 的 `DeviceProperties` 尚未应用伪装。
- 已将 `DeviceProperties → Add → PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0) → device-id=00190000` 写入仓库 daily 模板与 `~/gpu/config/config.daily.plist`，并提供 `~/gpu/deploy/apply-15bf-device-id.py`（带备份与 `ocvalidate`/`plutil` 校验）。ESP 重启后已卸载，本轮会话无 sudo，live ESP 修改与重启验证待完成。

### 2026-12-25 DeviceProperties 方案实测无效与 NVMTL profile 修复

- 18:09 重启后确认 OpenCore 已把 `/Volumes/ESP/EFI/OC/config.plist` 的 `DeviceProperties → Add` 注入到 `/efi/device-properties`（包含 `<00190000>`），但 `VGA@0` 的 `device-id` 仍为 `<bf150000>`，`system_profiler` 显示 `Device ID: 0x15bf`，`MTLCopyAllDevices().count` 仍为 0；说明该注入未覆盖 IOPCIDevice 属性，配置层伪装方案无效。
- 18:22 已从 live ESP、仓库 `src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist` 移除 `DeviceProperties` 项，回退前备份为 `~/gpu/backups/pre-15bf-device-id-20261225-182220/config.plist`，失败脚本归档到 `~/gpu/archive/failed-15bf-device-properties-20261225/`；ESP 配置 `ocvalidate` 与 `plutil -lint` 通过。
- 采用只重编 `NVMTLDriver.bundle` 的最小影响方案：`nvmtl_vk.c` 增加 `nvmtl_vk_profile_matches()`，用 `phx_hw_profiles` 判断 `SUPPORTED` 且 `gfx_target` 相同的 profile（覆盖 `0x15bf` Phoenix1 与 `0x1900` Hawk Point 780M），`nvmtl_phoenix_color_gtt()` 改用 profile 的 `gfx_ip` 判断；`src/nmplugin/build.sh` 链接 `src/common/phx_hw_profiles.c`。`tests/test_accelerator_selection.py` 通过（2 tests）。
- 已在本机下载 Vulkan-Headers 到 `~/gpu/Vulkan-Headers` 并构建 staged signed `NVMTLDriver.bundle`（`~/gpu/build/15bf-nvmtl/`，CDHash `dc2e7535b29dae3c6535857c98d2c3f71592e335`）；待 root 执行 `sudo ~/gpu/deploy/install-15bf-nvmtl.sh`（`swap --apply --allow-unlisted-cdhash` + `trust-sync --apply`）后重启验证 Metal。

### 2026-12-25 15bf Metal 3D 生效、2D WindowServer 回退与 allow-list 顺序修复

- 15bf 兼容版 NVMTLDriver 已安装（CDHash `dc2e7535b29dae3c6535857c98d2c3f71592e335`，swap 备份 `~/gpu/backups/swap-15bf-20261225-182426`）。重启后 Swift/Metal 探针显示默认设备 `AMD Phoenix captured profile (RADV PHOENIX)`、`all=1`；离屏 compute 结果精确、离屏三角形渲染像素读回 `BGRA=[128,64,255,255]`，确认 3D/Metal 路径正常。
- 2D 桌面未走 NVMTL：`debug.nmxaccel_headless=1` 时 WindowServer（PID 1015）日志为 `headless GPU: no device for WindowServer (it composites on the GPU that owns the display)`，显示为 `IONDRVFramebuffer` / 软件回退。首次登录时的 WindowServer PID 197 在启动早期 headless 仍为 0 时拿到 NVMTL，随后于 18:29:16 在 CoreAnimation `CA::OGL::Context::push_surface` 触发 `SIGABRT`（`/Library/Logs/DiagnosticReports/WindowServer-2026-12-25-182931.ips`），重登后出现白屏/软件覆盖层。
- 原因之一：`/Library/GPUBundles/nvmtl-allow.txt` 原为 `*` 后 `!WindowServer`，因首匹配生效使 `!WindowServer` 失效。2026-12-25 18:45 已改为 `!WindowServer` 在前、`*` 在后（备份 `~/gpu/config/nvmtl-allow.txt.bak.20261225-184448`）：未 armed 时从启动起拒绝 WindowServer，应用仍由 `*` 允许；待重启验证不再登录闪退/白屏。2D 桌面 GPU 加速需另行走 M2/PhxAMDFB 接管，当前 v2 固件路径仅提供固件 framebuffer + 应用 3D/Metal 加速。

## 2026-12-25 20:20 M2 零拷贝、EDID 路径修正与 VCN 启用

- 19:56 重启后确认 M2/`PhxAMDFB` 桌面 120 Hz 稳定运行，`debug.phxfb_zerocopy=1`、`phxfb_zc_async=1`、`phxfb_zc_flips=1749`、`zc_faults=0`，`phxfb_hwcursor=1`、`hwcur_errors=0`，`debug.phxfb_drr=1`，`PhxFBHiResModeFlag=Yes`；`phx-m2-rearm` 日志 `M2 REARM OK: phxfb-boot=1 committed`；WindowServer PID 197 无新崩溃。当前活动模式为 2048×1280@120，触摸板偏移暂按分辨率后遗症处理。
- 20:16 定位 EDID 未生效原因：本机 ACPI `PCI0._UID = 1`（DSDT `Name (_UID, One)`），macOS 的 canonical `DeviceProperties` path 需使用 `PciRoot(0x1)`；此前 `PciRoot(0x0)` 导致 OpenCore blob 存在但 `VGA@0`/`PhxAMDFB` 均无 `IODisplayEDID`，`PhxFBPanelWidthMm/HeightMm` 仍缺失。已将四份 daily 配置（仓库 `src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist`、ESP `/Volumes/ESP/EFI/OC/config.plist`）路径改为 `PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x0)`，`plutil -lint` 与 `ocvalidate` 通过，ESP SMBIOS 未变；备份 `~/gpu/backups/pre-edid-root1-20261225-201639/`（ESP 改前）与 `pre-edid-root1-20261225-201651/`。待下次重启验证真实 EDID/物理尺寸。
- 20:20 启用 VCN 4.0.2：安装官方 `phx-vcn.sh`、SHA256 校验通过的 `vcn_4_0_2.bin`，并基于 selector 125 ABI 本地构建缺失的 owner-supplied `phx-vcnstage`（源码 `~/gpu/build/vcnstage/phx-vcnstage.cpp`，安装为 `/Library/Application Support/Nullarc/phx-vcnstage`）；`local.nullarc.conf` 与 `~/gpu/config/local.nullarc.conf` 设置 `VCN_ENABLE=1`、`VCN_ARENA_SOURCE=1`、`VCN_GPUVM_ENABLE=0`；备份 `~/gpu/backups/pre-vcn-20261225-202040/`。手动执行 `phx-vcn.sh` 返回 `VCN OK: gate=1 fw_loaded=Yes arena_source=1 gpuvm=0 backing=uma-wb-chunk pool=134217728`，`stage rc=0`、`fw_addr=0x8008a10000`；`doctor` 的 `vcn_fw` 变为 PASS。VT 查询：Metal 初始化后 `avc1/avc3/hvc1/hev1/av01=True`、`vp09=False`；冷进程 `avc1=False`（`/Library/Video/Plug-Ins/PhxVcnVideoDecoder.bundle` 未安装，冷启动插件与 `NMTrustList`/AuxKC 留待后续）。`debug.phx_vcn_decodes/encodes=0`（真实播放前），错误/复位/挂起/VRAM/零拷贝 fault 计数均为 0。
- `sudo nullarc-ctl doctor`：`PASS=11 WARN=0 FAIL=1`；唯一 FAIL 为既有的 `boot_args_seal`（startup 配置缺 `sealed_contract.boot_args_sha256`），与本次修改无关。`POWER_TUNE_ENABLE=0`（`PhxCPPC` 未加载）、`PHX_GFXOFF/PHX_SDMA_UNHALT=0`、`phxfb_10bit=0`、睡眠/S4 仍未验证。

## 2026-12-25 21:15 软件光标、Power-tune/PhxCPPC 与 VCN GPUVM 准备

- `1440×900@120` 切换后硬件光标出现白框，定位为 scaled HOME 清空 `fZcHomeAddr` 后光标回退至 slot VA（系统内存映射）；按要求暂不修 `PhxAccel`，改用软件光标：`debug.phxfb_hwcursor=0`、`/Users/Shared/gpu/phxhwcursor-off`、两份 `local.nullarc.conf` 的 `HWCURSOR_ENABLE=0`。白框消失，缩放零拷贝仍正常。
- 构建 `PhxCPPC.kext` 1.0.4（MacKernelSDK 固定 `3f750085…`，CDHash `f8c69f6e14528ee41490c69eaa131a7cb4c937de`），安装到仓库 `EFI/OC/Kexts/` 与 ESP `/Volumes/ESP/EFI/OC/Kexts/`，并在 `src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist`、ESP 配置的 `Kernel → Add` 加入条目（紧跟 `SMCPhxSensor.kext`，MinKernel 25.0.0）；`ocvalidate`/`plutil` 通过，ESP SMBIOS 未变；`tools/build_efi.py` 保留列表同步加入。
- 安装 `/Library/Application Support/Nullarc/phx-power-tune.sh`（SHA256 `5ef7690f…`）与 `/Library/Preferences/local.nullarc.phx-power-tune.conf`，设置 `PM_CG=1`、`PM_MODE=1`、`CPPC_MAX=160`、`CPPC_EPP=160`、`PHX_SDMA_UNHALT=0`、`PHX_GFXOFF=0`、`PMF_WATCH=1`、`PMF_WATCH_WRITE=0`；两份 `local.nullarc.conf` 设 `POWER_TUNE_ENABLE=1` 与 `VCN_GPUVM_ENABLE=1`；dry-run 通过。备份：`~/gpu/backups/pre-powertune-vcngpuvm-20261225-211417/`。
- 保持关闭：10-bit SDR（`debug.phxfb_10bit=0`，不设 `phxfb-10bit`）、GFXOFF、SDMA0 unhalt、睡眠/S4。待重启验证 `PhxCPPC` 加载、`debug.phx_cppc_*` 出现、`debug.phx_pm_mode=1`/`pm_cg=1` 以及 `debug.phx_vcn_gpuvm=1`。

## 2026-12-25 21:26 电池与 SimpleHDA 声卡准备

- 电池：使用 VirtualSMC 1.3.8 自带 `SMCBatteryManager.kext`，新增固定 `ECEnabler.kext` 1.0.6（`versions.lock.json` 新增 `simplehda`/`ecenabler`，`fetch_deps.py` 14 项校验通过）；仓库与 ESP 的 `EFI/OC/Kexts` 均已复制，`tools/build_efi.py` 保留列表加入三项新 kext。
- 声卡：采用 `SimpleHDA.kext` 1.0.3（`SimpleHDA-Tahoe-v1.0.3-RELEASE.zip` SHA256 `b7876d9d…`，无需外置 AppleALC/VoodooHDA），当前已有 `DisableLinkeditJettison=true`、Lilu 1.7.2 ≥ 1.7.1；AZAL（`PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x6)`）注入 `layout-id=11`。
- 四份 daily 配置（`src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist`、ESP）均通过 `plutil -lint` 与 `ocvalidate`，顺序为 `Lilu → NMTrust → SimpleHDA → PhxBringup → VirtualSMC → SMCBatteryManager → ECEnabler → SMCPhxSensor → PhxCPPC`；ESP SMBIOS 未变。备份：`~/gpu/backups/pre-battery-simplehda-20261225-212557/`。
- 待重启验证电池与声卡；若 layout 11 无声，依次试 18/86/96/97/99/100/101，再考虑 `-shdavd` 通用后端或可选 HAL；同时验证此前 pending 的 `PhxCPPC`/power-tune/VCN GPUVM。

## 2026-12-25 21:57 Dock「App」总入口走 CPU

- 点击 Dock 最左「App」总入口（`Apps.app` / `com.apple.apps.launcher` Docklet）会触发 Dock 调起 `Spotlight.app` 的 App Library。Spotlight 预热 Vision/CoreSceneUnderstanding 时请求 `MPSNeuralNetwork.framework/Resources/default.metallib`，NVMTL 因神经网络内核风险拒绝加载；`MPSDevice::GetLibrary` 调 `MTLReportFailure` 导致 Spotlight `SIGABRT`，Dock 客户端退出，面板不出现；`mediaanalysisd`/`photoanalysisd` 也因同样原因崩溃。
- 按旧 `phxboot.sh` 的 CPU 回退方案，将 `/Library/GPUBundles/nvmtl-allow.txt` 改为 `!WindowServer` → `-Spotlight` → `-mediaanalysisd` → `-photoanalysisd` → `*`，让这些进程不获取 NVMTL 设备而走 CPU；普通 App 仍允许 Metal；未改 `NVMTL_ALLOW_NN`、未重签/AuxKC。同步 `~/gpu/config/nvmtl-allow.txt`，备份 `~/gpu/backups/pre-spotlight-cpu-20261225-215717/`。
- 验证：终止旧 Spotlight/mediaanalysisd/photoanalysisd 后，`open -b com.apple.apps.launcher` 使 Spotlight 保持运行并显示 App Library 窗口（`layer=23`、`844x577`）；无新 Spotlight `.ips`，无 `MPSNeuralNetwork`/`MTLReportFailure` 日志；WindowServer PID 197 未变，`debug.phxfb_zerocopy=1`、`zc_faults=0`、`debug.phxfb_drr=1`、`debug.phxfb_hwcursor=0` 正常。

## 2026-12-25 22:20 桌面 USB 中断修复准备（WujieXhciIntx）

- 现象：JEYI RTL9210 硬盘盒（内含 SanDisk SD9SN8W512G1）在 Windows 下正常、其他 USB 设备也正常，但在 macOS 下 C 口 10Gbps UAS 反复 `IOUSBHostStream::abortGated`/`MODE_SENSE_06 failed` 并整盘掉线，A 口 USB 2.0 BOT 也 `endpoint 0x81 timeout` 后被 `IOUSBMassStorageDriver` 连续 reset；手机在 A 口也表现为 ADB 慢和偶发掉线。判断为 AMD `15b9/15ba/15c0/15c1` xHCI 单 MSI 向量只由 interrupter 0 触发、而 AppleUSBXHCI 把 Bulk/Interrupt 完成事件放在 interrupter 1 导致的已知问题。
- 采用 `QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh` 的 `src/WujieXhciIntx/`（commit `1ad2513d9c6e876b68393867e61caa4246232c00`，MIT），源码在 `src/kexts/WujieXhciIntx/`，用 MacKernelSDK 编译到 `src/kexts/WujieXhciIntx.kext`，并在 `tools/build_efi.py` 中加入组装。
- `src/oc/config.plist` 的 `Kernel → Add` 末尾新增 `WujieXhciIntx.kext`（`Enabled=true`，`Arch=x86_64`，`MinKernel=25.0.0`，`MaxKernel=25.99.99`）；daily boot-args 末尾追加 `wujiexhci=1`。Recovery 配置未改。
- 本机原无 `iasl`，已通过 Homebrew 安装 `acpica`（`/usr/local/bin/iasl`）；`IASL=/usr/local/bin/iasl python3 tools/build_efi.py`、`python3 tools/personalize.py`、`IASL=/usr/local/bin/iasl ./tools/validate.sh` 全部通过，`ocvalidate` 无问题。
- 待实机验证：重启后等 45 秒，检查 `WujieXhciIntx loaded (boot-arg 1)` 与四个控制器 `mode 1 on 4 controllers`；`sysctl debug.wujiexhci` 为 1、`debug.wujiexhci_storms=0`；C 口 10Gbps 固态和 A 口 USB 2.0 固态均能秒认并挂载且无 reset；`adb push` 正常；Photo Booth 摄像头预览正常。失败时用 `sysctl debug.wujiexhci=0` 或移除 kext/boot-arg 回退。
- 22:31 已写入内置 ESP：`/Volumes/ESP/EFI/OC/Kexts/WujieXhciIntx.kext`、ESP `config.plist` 的 `Kernel → Add` 与 `boot-args`（`wujiexhci=1`）已更新；ESP `PlatformInfo`/SMBIOS 未变；`plutil -lint` 与 `ocvalidate` 通过；`~/gpu/config/config.daily.plist` 已同步。备份：`~/gpu/backups/pre-wujie-20261225-223143/ESP/`。待重启验证。

## 2026-12-25 22:49 M2 黑屏与旧恢复方案（截至 23:29）

- 22:34 读完苹果进度条后黑屏。`pmset` 显示 Sleep/Wakes 为 0，`debug.phx_pm_willsleep=0`。背光亮，CoreGraphics 在线显示数为 0。四次启动的时序复核见 12 月 26 日记录。
- 手动 `sudo launchctl kickstart -k system/com.apple.WindowServer` 后恢复：`online_count=1`、`1440x900 @120Hz`、WindowServer PID 2738；`phxfb_zc_faults=0`。
- 当时的实现中，`phx-m2-rearm.sh` 增加在线显示数与 `debug.phxfb_zc_flips>0` 校验（不满足不写 `phxfb-boot=1`）；`nullarc-boot-orchestrator.sh` phase 1b 在 v2 启动后检测到 online=0 自动 kickstart WindowServer，最多等 20 秒，仍失败且 PhxAMDFB 存在时清除 `phxfb-boot`。均通过 `bash -n`；rearm dry-run 通过（online=1 zc_flips=1）；备份 `~/gpu/backups/pre-display-recovery-20261225-224858/`。
- 22:51 重启后复核：`online_count=1`、`1440x900@120Hz`，orchestrator `display: online displays=1`，未再黑屏；但静止桌面在 15s 内 `zc_flips=0`，rearm 误报 `zc_flips=0->0` 而未写 `phxfb-boot=1`。22:55 修正 rearm：仅要求 `online>=1`，`zc_flips` 只做信息记录；三处副本同步，备份 `~/gpu/backups/pre-rearm-online-only-20261225-225532/`；实机 root 运行 rearm 输出 `M2 REARM OK: phxfb-boot=1 committed (... zc_flips=0 online=1)`，`nvram phxfb-boot=1` 已恢复。
- 23:20 再次黑屏。编排器和续期脚本曾短暂采到 `online=1`，随后显示离线。手动重启 WindowServer 后恢复。23:29 部署了 `ws_offline_log()`，根据历史日志自动重启 WindowServer，并阻止续期。备份保存在 `~/gpu/backups/pre-ws-logguard-20261225-232942/`。

## 2026-12-25 23:17 关闭日常启动日志/调试开销并启用 Cmd+V 临时 verbose

- 依据 `bootlog/boot.log`：内核启动到登录界面约 24s，最大项为 WindowServer 等待 PhxFB/PhxAMDFB/NMXAccel 与 M2 arming 约 10.5s；OpenCore 阶段的 10s Picker 等待与调试日志/报告写入不在内核 boot.log 内，但属于可关闭开销。
- 四份 daily 配置（`src/oc/config.plist`、`EFI/OC/config.plist`、`~/gpu/config/config.daily.plist`、ESP `/Volumes/ESP/EFI/OC/config.plist`）统一修改：`Misc → Boot → PollAppleHotKeys=true`、`TakeoffDelay=10000`、`Timeout=2`；`Misc → Debug → Target=0`、`AppleDebug=false`、`SysReport=false`（保留 `ApplePanic=true`、`DisableWatchDog=true`）；daily boot-args 去掉 `-v keepsyms=1 debug=0x100`，保留 `wujiexhci=1` 和全部功能参数。
- Recovery 模板与 ESP SMBIOS 未改动；备份：`~/gpu/backups/pre-bootlog-cleanup-20261225-231727/`（整份 ESP 与 `config.daily.plist`）。四份配置均通过 `plutil -lint` 与 `ocvalidate`；`docs/03-boot.md`、`docs/05-testing.md`、`docs/09-deployment.md` 已同步。
- 待重启验证：`nvram boot-args` 无 `-v keepsyms=1 debug=0x100`；Picker 约 2s 后进入默认启动项；在 Picker 选择 macOS 前点按/按住 `Cmd+V` 可临时进入 verbose；系统启动到登录界面及应用正常。

## 2026-12-26 M2 交接时序复核与候选修复

- 12 月 25 日 22:34、22:51、23:20、23:31 四次启动，释放前均为 `hold=1 opened=False`，释放后均为 `hold=0 opened=True`。head 0 计数分别增加 6、4、6、3 帧。四次均在释放后出现离线日志，正常的 22:51 也记录过 `Invalid display`。
- 23:31:47.402 释放，47.724 出现离线日志，48.276 原 WindowServer 识别到 AMD Phoenix，49.199 SkyLight 激活 Metal 合成器。53 秒时编排器因历史日志自动重启 WindowServer。新进程再次激活合成器，随后仍黑屏，CoreGraphics 的在线数和主显示 ID 均为 0。
- 候选已移除自动重启 WindowServer 的路径。离线测试覆盖分段等待、面板提前打开、持续离线、进程更换、单次回退、续期中断与 2D 栈采样。安装器已在临时目录验证安装、还原与中途失败回滚。
- 记录时系统仍运行 23:29 版脚本，`phxfb-boot` 已清除，`phxboot-m2` 标记仍在。待管理员安装、固件桌面复核及单次 M2 验收。[部署与验收步骤](09-deployment.md#部署与验收)

## 2026-12-26 00:43 补丁安装后首次固件启动

- 00:43:28 编排器报告 `firmware desktop`，00:43:48 完成，00:46:29 续期脚本确认 M2 未激活并跳过续期。两个系统 Shell 脚本与部署副本的摘要一致。启动记录中 HiDPI 合约为 `explicit`，GPU 队列、PM 和 claim 均完成。
- `IONDRVFramebuffer` 接管内屏，`debug.nmxaccel_headless=1`，`debug.nvaccelfb=0`，`debug.nvaccel_iop=0`，head 0 帧计数为 0。CoreGraphics 包含隐藏分辨率的枚举只返回一个模式，逻辑和渲染尺寸均为 2560×1600。
- `phxfbhires` 和 `phxfbhidpitrial=1` 均在实际启动参数中。`phxfb-boot` 缺失，`phxboot-m2` 仍在。续期标记仅对已通过验收的 M2 启动生效。下一步为[单次试启与验收](09-deployment.md#部署与验收)。

## 2026-12-26 00:53 单次 M2 试启黑屏

- 00:53:30 WindowServer 激活 Metal。00:53:38.066 切至模式 `0x100`，驱动报告 `source 2880x1800 is not the scanout's 2560x1600`。00:53:51 开启 DRR，00:53:57 才启用零拷贝。`phx_hidpi_present.h` 中首帧期限 `kFirstFrameBudgetNs` 为 2 秒。
- 启动检查判为成功，实际 head 0 停在 113，单色帧也为 113。后续 `nvaccel_iop_fail` 从 12103 增至 66225，`phxfb_zc_scaled_handed=0`，`PhxFBHiDpiFramesLatched=0`，`phxfb_zc_scaled_last_adm=4` 对应 `kAdmissionNoFrame`。原 WindowServer 仍在，CoreGraphics 在线数和主显示均为零。
- `phxfb-boot` 已消耗，`phxboot-m2.trial` 在，续期已暂停。下一次启动预期回到固件桌面。新候选已通过离线复现、安装还原和故障回滚测试。待管理员安装和实机确认。

## 2026-12-26 01:09 修订版安装后回到固件桌面

- 两个系统启动脚本在 01:08:48 更新，摘要与修订版一致。01:09:12 内核记录 `NVRAM phxfb-boot not set: leaving the firmware framebuffer this boot`。01:09:16 编排器确认固件桌面，01:09:30 完成启动。
- 内屏由 `IONDRVFramebuffer` 驱动，`headless=1`，head 0 帧数为 0。CoreGraphics 仅提供 2560×1600 原生 1× 模式。`phxfbhires`、`phxfbhidpitrial=1` 均在，WindowServer 的 armed-only 规则通过检查。
- `phxboot-m2.trial` 仍在，续期已暂停。此次确认了固件回退可以登录。修订版 M2 缩放路径待单次试启验证，`--trial` 会在设置启动变量前核对三个在用文件的摘要。[试启与验收](09-deployment.md#部署与验收)

## 2026-12-26 01:14 单次 M2 接管与登录后窗口恢复

- 释放后先启用同步零拷贝，原 WindowServer 激活 AMD Metal，head 0 到 436 帧，其中单色帧 4 帧。缩放帧交付 327 次，锁存标志为 1。内屏 1440×900 逻辑尺寸、2880×1800 渲染、120 Hz，鼠标正常。01:15:33 启用异步零拷贝。
- 01:15:23 起 WindowManager 持续报告桌面空间找不到显示器。终端、系统设置和 LocalSend 可切换到前台，窗口位于主屏范围内却未上屏。01:23:12 手动重载当前用户的 WindowManager 代理，三个原窗口均变为可见，用户确认恢复。原 WindowServer 和应用保留。至 01:29 未再出现同类错误。触发映射异常的具体时序待复核。[窗口恢复步骤](09-deployment.md#菜单栏切换但应用窗口没有出现)
- 异步阶段 `nvaccel_iop_ok_h0` 固定为 589，`nvaccel_iop_async_flips` 增至 14940，`phxfb_zc_scaled_handed` 增至 15420，提交失败、异步拒绝、缩放拒绝及零拷贝故障均为 0。验收候选已覆盖此计数路径和主屏可见窗口检查。108 项启动测试、3 项编排与续期测试及临时目录安装还原通过。
- `phxfb-boot` 已消耗，`phxboot-m2.trial` 仍在。待管理员安装验收修订并在当前桌面拖动窗口采样，跨启动稳定性待验证。[部署与验收](09-deployment.md#部署与验收)

## 2026-12-26 01:32 M2 续期后登录调暗

- 01:32:24 续期成功，01:32:57 再次开机。内屏在 01:33:21 进入 1440×900 HiDPI，原生与当前刷新率均为 120 Hz。01:34:09 再次记录 `M2 REARM OK`。
- 01:33:39.842 编排器启用 DRR 后驱动发出模式表刷新通知。39.851 背光重新绑定时恢复了 255/1024。40.960 CoreDisplay 记录 `Display removed`，40.972 将背光目标设为 0.498047，40.999 WindowManager 开始报告 `No display for space`。44.315 背光目标降至 0.249023。46.857 起有用户亮度写入，48.332 达到 0.933903。此后驱动 `user=956 active=956 dim=0`，`linear-brightness=956`，另两个亮度字段仍为 255。
- 前次 01:15:22.782 同样刷新了模式表，22.787 恢复 255/1024，23.893 出现空间映射错误。本次窗口管理代理持续运行，用户观察到调暗。怀疑登录附近的模式表重枚举同时影响背光恢复和空间映射。更早的初始模式设置也出现过 255，写入来源待查。
- 01:44:18 屏幕休眠。01:49:43 唤醒重设模式也记录到 255/1024，随后驱动读数回到 956/1024，DRR 通知计数仍为 1。此次唤醒异步零拷贝自动退回同步，01:49:55 记录一次缩放源和原生尺寸不匹配。提交失败计数稳定在 1，缩放帧持续增加，零拷贝故障为 0。
- 01:50 已核验 `/Users/Shared/gpu/phxdrr-off` 空标记、`phxboot-m2` 和 `phxfb-boot=1`。用已安装脚本及实际标记试跑，确认跳过 `debug.phxfb_drr=1`，仍安排 M2、缩放输出和零拷贝。标记在下次启动起生效，移除后恢复 60 Hz 选项。
- 离线 DRR 测试已按当前分支的 3 个基础模式更新，覆盖关闭 DRR 后仍可选择 1440×900 HiDPI，背光状态机 6477 项检查通过。[登录后亮度与窗口对照步骤](09-deployment.md#登录后背光变暗与桌面空间异常的对照)

## 2026-12-26 14:19 跳过 DRR 模式表刷新后的首次启动

- 14:19:42 开机，14:19:56.016 初始化原生模式时驱动记录背光 255/1024，14:19:56.411 恢复至 1024/1024。14:20:00.951 切换到 2880×1800 缩放模式，14:20:09 用户桌面启动。14:19:56.988 至 14:20:26.269，WindowServer 的 249 条背光写入均为 1.0。14:26 复核时，驱动目标、活动值和系统三个亮度参数均为 1024/1024。用户未察觉登录后调暗，其他功能正常。
- `phxdrr-off` 生效，`debug.phxfb_drr=0`，DRR 通知计数为 0。桌面启动后仍有 `Invalid display` 和亮度探测不支持的日志，显示离线、移除及 WindowManager 空间映射错误均为 0。此次启动未复现上次登录后的重新绑定与渐暗。观察期间未经历屏幕休眠唤醒。[对照与回退步骤](09-deployment.md#登录后背光变暗与桌面空间异常的对照)
- M2 Metal 已就绪，1440×900 HiDPI、120 Hz，异步零拷贝持续出帧。异步降级、提交失败和零拷贝故障计数均为 0。14:20:52 记录 `M2 REARM OK`，读回 `phxfb-boot=1`。

## 2026-12-26 14:32 定时关屏后内屏背光仍亮

- 接电时 `displaysleep=10`、`sleep=0`。14:32:54 系统记录关屏，14:33:08 WindowServer 进入显示休眠，随后又写入亮度 1.0。14:58 复核时 CoreGraphics 报告 `online=1 active=0 asleep=1`，PhxAMDFB 电源状态为 0，背光却为 `user=1024 active=1024 pwr=1 dim=0`。驱动记录的亮度写入顺序为 1、0、1024。
- 15:06:43 自然唤醒。切换模式时驱动短暂记录 255，WindowServer 恢复到 1.0。异步零拷贝回退至同步，15:06:47 记录一次 2880×1800 与 2560×1600 尺寸不匹配。随后缩放帧计数继续增加，提交失败计数为 1，零拷贝故障为 0。
- 15:06:52 系统记录用户目标 0.732504，15:07:05 背光写入达到该值。15:16:55 再次定时关屏，亮度先降到 1，随后归零。15:17:09.212 WindowServer 重新写入 0.732504，驱动报告 `user=750 active=750 pwr=1 dim=0`，CoreGraphics 仍为 `asleep=1`。此时 `linear-brightness=750`，其他两个亮度参数仍为 1024。
- 开机时 `PhxAMDFB::start` 从面板 PWM 读取初始亮度。上次 01:49 唤醒时系统记录 0.933903，约 956/1024。本次 14:19:44 驱动读到 1024/1024 并采用该值，模式切换时才出现 255。下次启动可对照关机前的最终值、接管时的 PWM 和登录后的 `linear-brightness`。
- 本地 PhxAccel 修复让 `setPowerState` 调用 `displayPower`，晚到的线性亮度写入只更新唤醒目标。原版重建与在用驱动逐字节一致。离线回放中原版复现重新点亮，修复版在目标值 1、750、956、1024 下均保持熄屏并在唤醒时恢复。候选尚待实机验证。验收时应看到内屏熄灭、`active=0 pwr=0 dim=1`，唤醒后亮度恢复，核对 1440×900 HiDPI、120 Hz 和出帧计数。

## 2026-12-26 15:27 关屏修复实测与重启亮度

- 运行中的 PhxAccel、磁盘和 AuxKC 均已核对为本地关屏修复版。15:27:15 关机前驱动亮度为 750/1024。15:27:35 重启后读到的面板 PWM 对应 1024/1024，15:27:46 WindowServer 写入 1.0，15:27:50 登录界面出现，15:29:06 完成登录。15:29:31 用户将亮度调为 0.793816，驱动对应 813/1024。
- 15:29:43 关屏时驱动记录 `active=0`，15:31:21 唤醒恢复 813。15:41:25 自动关屏，15:41:39 WindowServer 回写 0.793816 后仍是 `user=813 active=0 pwr=0 dim=1`。15:52:10 通知中心短时点亮内屏，恢复到 813，30 秒后取消唤醒。1440×900 HiDPI、120 Hz，异步回退计数为 1，提交失败与零拷贝故障均为 0。
- 用户登录服务已保存 0.793816，跨启动恢复待验证。登录界面另有本地可选驱动候选，在发布内屏参数前读取独立 NVRAM 变量 `phxfb-brightness`（十进制 1–1024）。正常关机或重启时检查线性亮度变化，已有变量被手动修改或删除时跳过保存。候选完成离线测试，待验证登录前 `PhxFBBacklightBootLevel`、实际亮度及下一次重启的保存结果。

## 2026-12-26 NullArc 部署整合与 NVMTLDriver 入库

- 完成当前仓库内构建：`git submodule update --init --recursive`、`python3 tools/fetch_deps.py`（23 个锁定依赖校验通过，含 `vulkan_headers` commit `b32b336a…` 与官方 `nullarc_release_v0130` tarball SHA256 `2edd2c41…`）、`python3 tools/build_kexts.py --with-phxaccel --with-nvmtl`、`IASL=/usr/local/bin/iasl python3 tools/build_efi.py`、`personalize.py --keep`、`personalize.py --profile recovery`、`tests/test_deploy.py` 与 `validate.sh` 全部通过。
- nullarc 子模块新增 `d6b515a5 fix(nmplugin): match NVMTL devices by supported GPU profile` 并推送到 fork 分支 `fix/display-hidpi-backlight-wake`。仓库生成的 `build/nvmtl/NVMTLDriver.bundle` 主二进制 SHA256 `ebe1db59886c0ca1e9d559268c55b0afb735a2afd693eacf661d490fdba22c16`、CDHash `46bbdbba37235d00665883aea7ed6e143d4fb226`；`codesign --verify --deep --strict` 通过。live 仍为旧 15bf 构建 `3c302076…`，待 root 应用。
- 新增 `tools/deploy.py`、`src/deploy/` 模板与 `tests/test_deploy.py`；`python3 tools/deploy.py stage` 初始化新 `~/gpu`（`deploy/deploy.py`、`payload/` 162 MB、最新 `tools/nullarc/`、`backups/`、`state/`、`logs/`、`README.md`）；旧 `~/gpu` 1.1 GB 全量归档到 `~/project/artifacts/hackintosh/gpu-preconsolidation-20261226/`。安装的最新版 `nullarc-ctl 1.0.0` `doctor` 只读结果为 `HEALTHY (PASS=9 WARN=3 FAIL=0)`；带 `--extra-binary` 的 `trust-sync --dry-run` 显示 `unique_cdhash_count=9`，未写入系统。
- 当前非 root 只读检查：`runtime` 7 项 OK（`phx-vcnstage` 按忽略 `LC_UUID` 判定一致）、`config` 5 项 OK、`phxaccel` OK；`startup` 16 项为 root-only（`UNKNOWN`，需 `sudo ~/gpu/deploy/deploy.py check`）；`nvmtl` 为 `DIFF`（live `3c302076…` vs staged `ebe1db59…`）。未修改 ESP、live 系统文件或 NVRAM；待 root 验证后可按[部署目录](09-deployment.md)应用。

## 2026-12-26 SMCPhxSensor 1.3.0：21J2 ITE IT5571 只读风扇读取实现

- 根据 Arch Linux Live 实测（EC 0x06/0xFE 恒为 41/0；ITE IT5571 芯片 ID `0x5571`，Fan1 XRAM `0x181E/0x181F`、Fan2 `0x1820/0x1821`，`RPM = 2156250 / count`），在 `src/kexts/nullarc` 提交 `163b9723 fix(smcphx): read fan RPM from ITE IT5571 tachometer on 21J2`。
- `SMCPhxSensor.kext` 版本升至 1.3.0：保留 `\_SB.GZFD.WMAE` 作为 G6+ AHP 首路径；WMAE 缺失/失败时，先读 SIO `0x4E/0x4F` 芯片 ID 并校验 `0x5571`，再通过 SIO `0x2E/0x2F` → I2EC `0x10/0x11/0x12` 读取两路 tachometer（高字节双读最多 5 次去抖）。`count=0`/`0xFFFF` 视为 stopped 的合法 0 RPM；两路有效时 `FNum=2`，任一路读取失败则 invalid（fail-closed）。新增只读 sysctl：`debug.phx_smc_fan_source`、`debug.phx_smc_ite_chip_id`、`debug.phx_smc_fan0_count`、`debug.phx_smc_fan1_count`。
- 只读边界：端口访问仅限 SIO `0x4E/0x4F`（反汇编确认只有 `inb/outb $0x4e/$0x4f`），写入仅用于选择 SIO/I2EC 地址/数据寄存器；不写 EC `0x62/0x66`、不写 PWM/控制/tachometer，无 `wrmsr`，仍只有一处 `configWrite32`（SMN index latch）。`test_smcphx_fan.py` 16 项全部通过（含 built kext 的零 `wrmsr`/端口检查）；`test_smcphx` ASan/UBSan 全部通过。
- 新构建 `build/kexts/SMCPhxSensor.kext` 1.3.0，主二进制 SHA256 `767824b970653e712204f376be0e8aaf73450d612d1b189244464a65718cb3f2`，UUID `1E1FD628-4292-3CEC-A916-AFA28BB0399C`，`codesign --verify --deep --strict` 通过。已组装到 `build/EFI/OC/Kexts/SMCPhxSensor.kext`；ESP 尚未同步，待更新内置 EFI 并重启后核对 `debug.phx_smc_fan_source=2`、`debug.phx_smc_ite_chip_id=21873`、`debug.phx_smc_fan_count=2` 及 CPU 负载下 `F0Ac`/`F1Ac` 与 Linux 基准一致。

## 2026-12-26 23:25 移除用户态亮度代理与 deploy 检查清理

- 停止并移除旧用户态亮度代理 `local.nullarc.brightness`：备份到 `~/gpu/backups/pre-brightness-agent-20261226-232344/`（包含 LaunchAgent plist、`phx-brightness`、`brightness.plist` 和日志）；`launchctl bootout gui/501/local.nullarc.brightness` 后确认服务不存在、无 `phx-brightness` 进程，用户级 `LaunchAgents` 与 `Application Support/Nullarc` 已清空。保留 `local.nullarc.boot`、`local.nullarc.phx-m2-rearm` 和 EFI 启动项；跨重启亮度改由 `PhxAccel` 的 `phxfb-brightness` 负责，待重启验证。
- `tools/deploy.py`：`stage` 跳过 `build/firmware/copyright.txt`（仅保留在构建目录，不部署、不检查），`startup` 目标由 16 项降为 15 项；manifest 去掉重复的 `raw_sha256` 与重复文件名判断；`check` 新增 bundle 附带文件、PhxAccel AuxKC UUID/路径、NMTrustList 的 NVMTL/VCN CDHash 校验；`apply phxaccel`/`apply nvmtl` 在主程序一致但 AuxKC/信任链不一致时执行修复而非直接跳过。`tests/test_deploy.py` 6 项全部通过，`python3 tools/deploy.py stage` 已更新 `~/gpu/payload`、`~/gpu/deploy/deploy.py` 和 `~/gpu/state/staged.json`。
- 非 root 复核 `~/gpu/deploy/deploy.py check runtime config phxaccel nvmtl` 全部 OK：`runtime` 7 项、`config` 5 项、`phxaccel` 主程序 + 2 files + AuxKC、`nvmtl` 主程序 + 10 files + trust（NVMTL `46bbdbba37` + VCN `ed3251db5b`，共 11 hashes）；`startup` 15 项为 root-only `UNKNOWN`，待 `sudo ~/gpu/deploy/deploy.py check` 复核。`copyright.txt` 已不在 payload 或 manifest 中。

## 2026-12-26 23:34 传感器 TUI 与 1.3.0 实测

- 重启后 `SMCPhxSensor 1.3.0` 已加载：`debug.phx_smc_fan_source=2`、`debug.phx_smc_ite_chip_id=21873 (0x5571)`、`debug.phx_smc_fan_count=2`，加载初期双风扇 `fan0=3327 RPM / count 648`、`fan1=2652 RPM / count 813`，`fan_errors=0`；随后空闲时两路正常回落到 `0 RPM / count 0`。CPU/GPU 温度与功耗读数正常，`SMC errors=0`；亮度由 `PhxAccel` 内置机制恢复为 768/1024，旧亮度代理已移除。
- 新增只读 TUI `tools/sensors_tui.py`（curses，仅调用 `sysctl debug.phx_smc_*`）：显示 CPU/GPU 温度功耗、两路风扇 RPM/count、backend/chip、错误计数、load、峰值与 sparkline；按键 `q` 退出、`p` 暂停、`r` 清空历史；支持 `--ascii`、`--interval`、`--history`、`--once`。`tests/test_sensors_tui.py` 7 项全部通过；伪终端交互运行可正常刷新并退出，`python3 tools/sensors_tui.py --once` 实测显示 `FNum 2 / backend ITE IT5571 / chip 0x5571`。

## 2026-12-27 00:15 瞬态 GPU/M2 故障自动恢复逻辑

- 问题复盘：23:51 GB7 OpenCL 触发 GPU hang（`debug.phx_hang_kills 0->3`），`phx-zerocopy.sh` watchdog 写 `phxzc-off`；23:55 首次 M2 重试因 `m2-scanout-stalled` 失败，`m2_fail()` 删除 `phxboot-m2` 并回退固件桌面，导致必须手动清理 `phxzc-off`、重建 `phxboot-m2`、写 `phxfb-boot=1` 才能恢复 M2 + zero-copy。
- nullarc `b6c0b85` 增加一次自动重试：zero-copy 首次故障写 `phxzc-auto` + `phxzc-off`，orchestrator 会在下一次启动 phase 1 前清除瞬态 `phxzc-off`（手动 `phxzc-off` 无 `phxzc-auto` 仍保持持久），`phx-zerocopy.sh` 稳定 60 秒后清除 `phxzc-auto`，重试期间再次故障则删除 `phxzc-auto` 并保留持久 `phxzc-off`；M2 首次失败保留 `phxboot-m2` 并写 `phxboot-m2.retry`，固件桌面启动完成后 orchestrator 自动写入下一次 `phxfb-boot=1`，`phx-m2-rearm.sh` 在 `M2 REARM OK` 后清除 `phxboot-m2.retry`，二次失败才 disarm。
- 测试：`tests/test_nullarc_ctl.py` 19 项通过；新增 `tests/test_zerocopy_recovery.py` 3 项（首次故障瞬态、二次故障升级持久、手动 kill switch 持久、稳定后清除 auto）通过；`phx-zerocopy.sh`、`phx-m2-rearm.sh`、生成的 orchestrator `bash -n` 通过。父仓库子模块更新到 `b6c0b85`，`build/runtime` 已重建，`validate.sh` 与 `tests/test_deploy.py` 通过；live 系统文件未修改，待 root `sudo ~/gpu/deploy/deploy.py apply runtime --apply` 安装后下次启动生效。
