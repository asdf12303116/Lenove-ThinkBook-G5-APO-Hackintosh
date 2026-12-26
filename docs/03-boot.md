# 引导设计

仓库维护两份脱敏 OpenCore 配置模板，对应两种用途：

| Profile | 源文件 | 生成/使用位置 | 用途 |
| --- | --- | --- | --- |
| `daily` | `src/oc/config.plist` | `build_efi.py` 组装 `build/EFI` → `personalize.py` 注入本机 SMBIOS / 内置 ESP | 已安装系统的日常启动：严格 AMFI + nullarc |
| `recovery` | `src/oc/config.recovery.plist` | `personalize.py --profile recovery` → `build/EFI-recovery` / Ventoy 镜像 | Recovery / 安装介质：保留 Recovery 阶段需要的 AMFI 放行配置 |

两者不混用：内置 ESP 使用 daily，Ventoy U 盘镜像使用 recovery。目录与清理记录见 [09-deployment.md](09-deployment.md)。

## 1. 版本基线

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| OpenCore | 1.0.8 | `OpenCore.efi`、驱动、工具、`ocvalidate`、`macserial`、`macrecovery` 均来自官方 RELEASE 包 |
| 当前 Recovery | macOS 26.6.2 (25G83), Darwin 25.6.0 | 来自本地 BaseSystem.dmg 的 SystemVersion.plist |
| 当前桌面 | macOS 26.7.5 (25G450), Darwin 25.6.0 | 实机已安装系统版本 |
| SMBIOS | `MacBookPro16,1` | `ProcessorType=3841`，`SpoofVendor=true`，`CustomSMBIOSGuid=true`；仓库模板为空占位值，由 `personalize.py` 注入 |
| AMD 内核补丁 | 26.x 条目 | 参考 `AMD-OSX/AMD_Vanilla` 及 XiaoXin 仓库在 `0622d824` 的配置整理；补丁带 `MinKernel`/`MaxKernel` 版本范围 |
| nullarc | v0.13.0 | `NMTrust.kext`、`PhxBringup.kext`（kKextBuild=36）、`SMCPhxSensor.kext`、`PhxCPPC.kext`（1.0.4）、PhxGPU/v0.13.0 |

> 同方参考配置使用 macOS 26.7.2（25G332）。AMD 补丁必须与当前 Darwin 版本匹配，macOS 更新后先复核 `Kernel → Patch` 的版本范围和来源。

## 2. ACPI

保留全部原厂 SSDT，依次加载 `SSDT-CPUR.aml`、`SSDT-EC-USBX.aml`、`SSDT-XOSI.aml`。唯一的 Patch 限定在 DSDT 内，将 `_OSI` 改名为 `XOSI`。只有 Darwin 下的 `Windows 2015` 查询会被强制设为真。EC 与 USBX 使用原生 `_OSI` 判断 Darwin。详见 [ACPI 依据](02-acpi.md)。

## 3. 驱动与工具

| 文件 | 位置 | 作用 |
| --- | --- | --- |
| `OpenHfsPlus.efi` | `Drivers` | 读取 HFS+ 卷 |
| `ExFatDxe.efi` | `Drivers` | 读取 exFAT 卷（Ventoy A 模式读取 Recovery）；来自 OcBinaryData |
| `Ps2KeyboardDxe.efi` | `Drivers` | 在 OpenCore/OpenShell 阶段提供内置 PS/2 键盘 |
| `OpenRuntime.efi` | `Drivers` | OpenCore 运行时服务（必需） |
| `OpenCanopy.efi` | `Drivers` | 图形化 Picker（主题资源在 `Resources/`） |
| `ResetNvramEntry.efi` | `Drivers` | Picker 中的清空 NVRAM 入口 |
| `OpenShell.efi` | `Tools` | 故障时进入 UEFI Shell 检查/替换文件 |

**没有加载 `OpenUsbKbDxe.efi`**：它与 `UEFI → Input → KeySupport=true` 冲突，且与 `Ps2KeyboardDxe.efi` 不应共存。USB 键盘在 Picker 中由固件输入协议 + `KeySupport` 提供。

## 4. Kexts

### daily（内置 ESP）

`build/EFI/OC/Kexts` 中保存 daily profile 所需全部 kext；`templates/EFI` 不保存 kext，上游依赖由 `fetch_deps.py` 提供，本地 kext 由 `build_kexts.py` 输出后再由 `build_efi.py` 复制。顺序如下：

| 顺序 | Kext | 作用 |
| --- | --- | --- |
| 1 | `Lilu.kext` | 内核补丁框架 |
| 2 | `NMTrust.kext` | nullarc 严格 AMFI 插件（必须紧跟 Lilu） |
| 3 | `SimpleHDA.kext` | macOS Tahoe+ HDA 音频（1.0.3，恢复 AppleHDA；位于 Lilu 之后） |
| 4 | `PhxBringup.kext` | nullarc v2 Radeon bring-up（MinKernel 25.0.0） |
| 5 | `VirtualSMC.kext` | 模拟 SMC |
| 6 | `SMCBatteryManager.kext` | VirtualSMC 电池管理插件（1.3.8） |
| 7 | `ECEnabler.kext` | EC 多字节字段支持（1.0.6） |
| 8 | `SMCPhxSensor.kext` | Zen 4 只读传感器插件（MinKernel 25.0.0） |
| 9 | `PhxCPPC.kext` | NullArc CPPC/DYTC 功耗控制（1.0.4，MinKernel 25.0.0） |
| 10 | `AppleMCEReporterDisabler.kext` | 屏蔽 `AppleIntelMCEReporter` |
| 11 | `ForgedInvariant.kext` | 稳定 AMD TSC |
| 12 | `RestrictEvents.kext` | CPU 名称与 `sbvmm` 事件处理 |
| 13 | `VoodooPS2Controller.kext` | PS/2 控制器 |
| 14 | `…/VoodooPS2Keyboard.kext` | 内置键盘 |
| 15 | `…/VoodooI2CServices.kext` | I2C 服务 |
| 16 | `…/VoodooGPIO.kext` | GPIO 中断/引脚 |
| 17 | `…/VoodooInput.kext` | 输入事件聚合 |
| 18 | `VoodooI2C.kext` | I2C 总线 |
| 19 | `VoodooI2CHID.kext` | I2C HID 触摸板 |
| 20 | `RealtekRTL8111.kext` | RTL8168 有线网卡 |
| 21 | `AirportMtkWlan.kext` | MediaTek MT7921 Wi-Fi（MinKernel 25.0.0） |

daily 不再包含 `AMFIPass.kext`、`AirportMtkBtFw.kext`、`AirportMtkBtPatcher.kext`（蓝牙驱动曾触发重启 panic，已禁用并清理）。

### recovery（Ventoy / 安装介质）

`src/oc/config.recovery.plist` 保留 Recovery 阶段需要的旧配置：包含 `AMFIPass.kext`、`amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta` 与 `7F080000` SIP；不包含 nullarc GPU kext 与 `AirportMtkWlan`。`personalize.py --profile recovery` 会从 `.cache/deps/amfipass/AMFIPass.kext` 注入 Recovery kext 并裁剪未引用项。

## 5. 内核补丁与 Quirks

- `Kernel → Patch` 保留 AMD_Vanilla 系列补丁，覆盖：
  - CPUID/核心数、`GenuineIntel` 检查、`rdmsr/wrmsr` 绕过；
  - `IOPCIFamily` 10-bit tag 修复（26.0+）；
  - `thread_invoke/thread_dispatch` 非单调时间 panic（26.4+ 条目）；
  - PAT/MTRR 修复（15.0+）。
- `Booter → Quirks`：`AvoidRuntimeDefrag`、`DevirtualiseMmio`、`EnableSafeModeSlide`、`ProvideCustomSlide`、`RebuildAppleMemoryMap`、`SetupVirtualMap`、`SyncRuntimePermissions` 启用；`ResizeAppleGpuBars=-1`。
- `Booter → MmioWhitelist`：保留 7 个标准 AMD 平台区间（ERAX、HPET、fTPM、FCH AcpiMmio/PMIO/SMI、FCH UART/I2C/AOAC、LAPIC、SPI Flash）。
- `Kernel → Quirks`：`CustomSMBIOSGuid`、`DisableIoMapper`、`DisableLinkeditJettison`、`LapicKernelPanic`、`ProvideCurrentCpuInfo`、`SetApfsTrimTimeout=-1` 启用；`PanicNoKextDump=false`。
- `UEFI → Quirks`：`ReleaseUsbOwnership=true`、`RequestBootVarRouting=true`。

## 6. NVRAM 与安全

### daily

```text
boot-args = revpatch=cpuname,sbvmm ipc_control_port_options=0 bt_pcie_srs=1 bt-transport-override=0 phx780m=1 phx_uma_vram=2 phxfbhires phxfbhidpitrial=1 wujiexhci=1
csr-active-config = 03080000  # 0x803，最小运行时 SIP
SecureBootModel = Disabled
DeviceProperties → Add = PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x0) → IODisplayEDID (128-byte edid.bin)
```

- 不包含 `amfi=0x80`、`amfi_get_out_of_my_way=0x1`、`-amfipassbeta`、`phxdebug=1`；日常不再带 `-v keepsyms=1 debug=0x100`，需要临时 verbose 时在 Picker 中用 `Cmd+V`（`PollAppleHotKeys=true`）或临时改 boot-args；
- `DeviceProperties → Add` 仅保留真实面板 EDID（`hwinfo/other/edid.bin`，源 SHA256 `d8b84c8c76607ca5…`），不使用 `device-id` 伪装；本机 ACPI `PCI0._UID = 1`，macOS 的 canonical device path 必须用 `PciRoot(0x1)/Pci(0x8,0x1)/Pci(0x0,0x0)`（`PciRoot(0x0)` 不会被匹配），等待重启验证 `PhxFBPanelWidthMm/HeightMm` 与真实面板 ID `0e6f:1615`；15bf 由用户态 NVMTLDriver 按 `phx_hw_profiles` profile 匹配，见 [部署目录](09-deployment.md)；
- `NVRAM → Delete` 包含 `boot-args`、`csr-active-config`（以及 `DefaultBackgroundColor`、蓝牙遗留键与 `revpatch`/`revcpuname`/`revcpu`/`rtc-blacklist` 等条目）；
- NVRAM Add 中保留 `revpatch=sbvmm,cpuname`、`revcpu=1` 与 CPU 名称 `AMD Ryzen 7 7840H with Radeon 780M Graphics`；
- `UEFI → Output → ProvideConsoleGop=true` 提供早期固件 GOP 显示。

### recovery

保留旧的安全放行配置：`boot-args` 含 `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta`，`csr-active-config = 7F080000`，配合 `AMFIPass.kext` 让 Recovery 通过 AppleKeyStore 初始化。

## 7. Picker 与调试

- `PickerMode=External`，使用 OpenCanopy 图形化界面，主题 `Acidanthera\Chardonnay`；
- `PickerAttributes=17`，`ShowPicker=true`，`HideAuxiliary=false`，`Timeout=2`；
- `PollAppleHotKeys=true`，`TakeoffDelay=10000`（10ms）：在 Picker 中选择 macOS 条目前点按或按住 `Cmd+V` 可临时进入 verbose，另支持 `Cmd+S` 单用户、`Cmd+R` Recovery、`Shift+Enter` 安全模式；
- 主题资源位于 `build/EFI/OC/Resources/Font` 和 `build/EFI/OC/Resources/Image/Acidanthera/Chardonnay`（模板静态目录及依赖生成）；
- `ScanPolicy=0`，允许扫描 USB 上的 Recovery；
- `Misc → Debug`：`Target=0`、`SysReport=false`、`AppleDebug=false`、`ApplePanic=true`、`DisableWatchDog=true`；日常启动不写 OpenCore/boot.efi 日志、不导出 SysReport；
- 需要深入排查时优先从调试 U 盘 EFI 启动，并临时开启 `-v keepsyms=1 debug=0x100`、`Target=67`、`AppleDebug=true`、`SysReport=true`；OpenCore 1.0.8 RELEASE 不输出自身 `OC:` 调试日志，需要观察各驱动阶段耗时应使用 DEBUG 构建；
- 日志/SysReport 可能包含机器标识，只保存在本地，不提交。

## 8. 安全边界

- 仓库配置源 `src/oc/config.plist` / `src/oc/config.recovery.plist` 的序列号/MLB 为空、UUID 为全零、ROM 为全零；
- `tools/personalize.py --profile daily|recovery` 在 `build/EFI` / `build/EFI-recovery` 生成唯一 SMBIOS；
- 不要直接把仓库模板当作日常 EFI，也不要把 `build/SMBIOS*.txt` 发给别人；
- 内置 ESP 的个人 SMBIOS 只保存在本机 ESP 与 `~/gpu` 备份中，不进入仓库或文档。
