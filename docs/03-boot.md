# 引导设计

配置模板：`src/oc/config.plist`，构建时复制为 `EFI/OC/config.plist`。上游版本与哈希见 `versions.lock.json`。

## 1. 版本基线

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| OpenCore | 1.0.8 | `OpenCore.efi`、驱动、工具、`ocvalidate`、`macserial`、`macrecovery` 均来自官方 RELEASE 包 |
| 当前 Recovery | macOS 26.6.2 (25G83), Darwin 25.6.0 | 来自本地 BaseSystem.dmg 的 SystemVersion.plist |
| SMBIOS | `MacBookPro16,1` | `ProcessorType=3841`，`SpoofVendor=true`，`CustomSMBIOSGuid=true` |
| AMD 内核补丁 | 26.x 条目 | 参考 `AMD-OSX/AMD_Vanilla` 及 XiaoXin 仓库在 `0622d824` 的配置整理；补丁带 `MinKernel`/`MaxKernel` 版本范围 |

> 同方参考配置使用 macOS 26.7.2（25G332），本机当前 Recovery 为 26.6.2（25G83）。AMD 补丁必须与当前 Darwin 版本匹配，Recovery 更新后先复核 `Kernel → Patch` 的版本范围和来源。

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

**没有加载 `OpenUsbKbDxe.efi`**：它与 `UEFI → Input → KeySupport=true` 冲突，且与 `Ps2KeyboardDxe.efi` 不应共存。USB 键盘在 Picker 中由固件输入协议 + `KeySupport` 提供；若某台机器固件键盘协议异常，再单独评估替换方案，不能同时启用。

## 4. Kexts

| 顺序 | Kext | 作用 | 本阶段说明 |
| --- | --- | --- | --- |
| 1 | `Lilu.kext` | 内核补丁框架 | 必需 |
| 2 | `AMFIPass.kext` | AMFI 放行 | Recovery 阶段按 7840 参考与 nullarc Sample.plist 启用 |
| 3 | `VirtualSMC.kext` | 模拟 SMC | 必需 |
| 4 | `AppleMCEReporterDisabler.kext` | 屏蔽 `AppleIntelMCEReporter` | codeless，无二进制 |
| 5 | `ForgedInvariant.kext` | 稳定 AMD TSC | 避免多核时间漂移 |
| 6 | `RestrictEvents.kext` | CPU 名称与 `sbvmm` 事件处理 | Recovery 阶段配合 `revpatch=cpuname,sbvmm` |
| 7 | `VoodooPS2Controller.kext` | PS/2 控制器 | 仅键盘插件被单独加载 |
| 8 | `…/VoodooPS2Keyboard.kext` | 内置键盘 | 不加载 PS2 鼠标/触摸板插件 |
| 9 | `…/VoodooI2CServices.kext` | I2C 服务 | 来自 `VoodooI2C.kext` 内置插件 |
| 10 | `…/VoodooGPIO.kext` | GPIO 中断/引脚 | 对应 `_SB.GPIO` |
| 11 | `…/VoodooInput.kext` | 输入事件聚合 | 仅使用 VoodooI2C 这一份 |
| 12 | `VoodooI2C.kext` | I2C 总线 | 对应 `_SB.I2CA` |
| 13 | `VoodooI2CHID.kext` | I2C HID 设备 | 按 `PNP0C50` 匹配本机活动的触摸板设备 |
| 14 | `RealtekRTL8111.kext` | RTL8168 有线网卡 | 便于 Recovery 联网安装 |

Recovery 仓库配置**没有**：`NVMeFix`、`PhxBringup`、`PhxCPPC`、`NMTrust`、`AppleALC`、`VoodooHDA`、`AirportMtkWlan`、`SMCBatteryManager`、USB 端口映射、xHCI 专用补丁。安装后机器 EFI 增加了 AirportMtkWlan 2.4.7，已观察到 Wi-Fi 接口活动；这个增量尚未同步到仓库模板。

`AMFIPass.kext` 和 `RestrictEvents.kext` 只用于 Recovery 阶段：前者配合 `amfi=0x80` 解决 AMD 在 AppleKeyStore 初始化阶段提前 panic 的问题；按[当前 nullarc 接入方案](07-nullarc.md)进行安装后配置时，移除 `AMFIPass.kext` 和 `amfi=0x80` 相关参数，改用 `NMTrust.kext`。

## 5. 内核补丁与 Quirks

- `Kernel → Patch` 保留 AMD_Vanilla 系列补丁，覆盖：
  - CPUID/核心数、`GenuineIntel` 检查、`rdmsr/wrmsr` 绕过；
  - `IOPCIFamily` 10-bit tag 修复（26.0+）；
  - `thread_invoke/thread_dispatch` 非单调时间 panic（26.4+ 条目）；
  - PAT/MTRR 修复（15.0+）。
- `Booter → Quirks`：`AvoidRuntimeDefrag`、`DevirtualiseMmio`、`EnableSafeModeSlide`、`ProvideCustomSlide`、`RebuildAppleMemoryMap`、`SetupVirtualMap`、`SyncRuntimePermissions` 启用；`ResizeAppleGpuBars=-1`。
- `Booter → MmioWhitelist` 按参考配置加入 7 个标准 AMD 平台区间（ERAX、HPET、fTPM、FCH AcpiMmio/PMIO/SMI、FCH UART/I2C/AOAC、LAPIC、SPI Flash），避免 `DevirtualiseMmio` 取消关键运行时映射导致早期 panic。
- `Kernel → Quirks`：`CustomSMBIOSGuid`、`DisableIoMapper`、`DisableLinkeditJettison`、`LapicKernelPanic`、`ProvideCurrentCpuInfo`、`SetApfsTrimTimeout=-1` 启用；`PanicNoKextDump=false` 以便首轮排查看到 kext 信息。
- `UEFI → Quirks`：`ReleaseUsbOwnership=true`、`RequestBootVarRouting=true`。

## 6. NVRAM

`boot-args`：

```text
-v keepsyms=1 debug=0x100 revpatch=cpuname,sbvmm ipc_control_port_options=0 amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta
```

- `-v keepsyms=1 debug=0x100`：首轮排查必须保留；
- 当前配置未设置 `-vi2c-force-polling`。桌面 IORegistry 中 `TPD7` 报告 `Interrupt Mode = GPIO`、`gpioPin = 8`。
- `revpatch=cpuname,sbvmm` + `RestrictEvents`、`ipc_control_port_options=0`：与 7840 参考配置一致；
- `amfi=0x80 amfi_get_out_of_my_way=0x1 -amfipassbeta`：配合 `AMFIPass.kext` 让 Recovery 通过 AppleKeyStore 初始化；
- 暂不包含 `phxdebug=1`、`alcid=...`（GPU/音频阶段再加）。

`csr-active-config = 7F080000`，与 7840 参考及 nullarc Sample.plist 一致；`SecureBootModel=Disabled`；`csr-active-config` 和 `boot-args` 都列入 `NVRAM → Delete`，避免 NVRAM 中旧值覆盖。

## 7. Picker 与调试

- `PickerMode=External`，使用 `OpenCanopy.efi` 图形化界面，主题 `Acidanthera\Chardonnay`；
- `PickerAttributes=17`，`ShowPicker=true`，`HideAuxiliary=false`，`Timeout=10`；
- 主题资源位于 `EFI/OC/Resources/Font` 和 `EFI/OC/Resources/Image/Acidanthera/Chardonnay`；
- `ScanPolicy=0`，允许扫描 USB 上的 Recovery；
- `Misc → Debug`：`Target=67`、`SysReport=true`、`AppleDebug=true`、`ApplePanic=true`；
- 日志会写入 EFI 分区根目录并可能包含机器标识，只保存在本地 U 盘，不提交。

## 8. 安全边界

- 仓库模板 `EFI/OC/config.plist` 的序列号/MLB 为空、UUID 为全零、ROM 为全零；
- `tools/personalize.py` 在 `build/EFI` 生成唯一 SMBIOS，`build/` 已被忽略；
- 不要直接把仓库模板当作日常 EFI，也不要把 `build/SMBIOS.txt` 发给别人。
