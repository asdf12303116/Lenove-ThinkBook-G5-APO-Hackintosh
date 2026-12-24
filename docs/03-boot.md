# 引导设计

配置模板：`src/oc/config.plist`，构建时复制为 `EFI/OC/config.plist`。上游版本与哈希见 `versions.lock.json`。

## 1. 版本基线

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| OpenCore | 1.0.8 | `OpenCore.efi`、驱动、工具、`ocvalidate`、`macserial`、`macrecovery` 均来自官方 RELEASE 包 |
| 目标系统 | macOS 26.7.2 (25G332) | 与 nullarc v0.12.0 验证基线一致；实际 Recovery 版本以 macrecovery 下载结果为准 |
| SMBIOS | `MacBookPro16,1` | `ProcessorType=3841`，`SpoofVendor=true`，`CustomSMBIOSGuid=true` |
| AMD 内核补丁 | 26.x 条目 | 参考 `AMD-OSX/AMD_Vanilla` 及 XiaoXin 仓库在 `0622d824` 的配置整理；补丁带 `MinKernel`/`MaxKernel` 版本范围 |

> AMD 补丁必须与目标 macOS 的 Darwin 版本匹配。若 macrecovery 实际下载的系统不是 26.x，或升级到新的 26.x 子版本，先复核 `Kernel → Patch` 的版本范围和来源，再启动。

## 2. ACPI

加载 `SSDT-CPUR.aml`、`SSDT-USBX.aml`、`SSDT-XOSI.aml`，并在 DSDT 内把 `_OSI` 改名为 `XOSI`。依据见 [02-acpi.md](02-acpi.md)。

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
| 2 | `VirtualSMC.kext` | 模拟 SMC | 必需 |
| 3 | `AppleMCEReporterDisabler.kext` | 屏蔽 `AppleIntelMCEReporter` | codeless，无二进制 |
| 4 | `ForgedInvariant.kext` | 稳定 AMD TSC | 避免多核时间漂移 |
| 5 | `VoodooPS2Controller.kext` | PS/2 控制器 | 仅键盘插件被单独加载 |
| 6 | `…/VoodooPS2Keyboard.kext` | 内置键盘 | 不加载 PS2 鼠标/触摸板插件 |
| 7 | `…/VoodooI2CServices.kext` | I2C 服务 | 来自 `VoodooI2C.kext` 内置插件 |
| 8 | `…/VoodooGPIO.kext` | GPIO 中断/引脚 | 对应 `_SB.GPIO` |
| 9 | `…/VoodooInput.kext` | 输入事件聚合 | 仅使用 VoodooI2C 这一份 |
| 10 | `VoodooI2C.kext` | I2C 总线 | 对应 `_SB.I2CA` |
| 11 | `VoodooI2CHID.kext` | I2C HID 设备 | 按 `PNP0C50` 匹配本机活动的触摸板设备 |
| 12 | `RealtekRTL8111.kext` | RTL8168 有线网卡 | 便于 Recovery 联网安装 |

本阶段**没有**：`RestrictEvents`、`NVMeFix`、`PhxBringup`、`PhxCPPC`、`NMTrust`、`AMFIPass`、`AppleALC`、`VoodooHDA`、`AirportMtkWlan`、`SMCBatteryManager`、USB 端口映射、xHCI 专用补丁。`RestrictEvents` 只影响 CPU 名称和更新事件，`NVMeFix` 只影响内置 NVMe 电源管理，二者都延后到安装成功后按需加回。

## 5. 内核补丁与 Quirks

- `Kernel → Patch` 保留 AMD_Vanilla 系列补丁，覆盖：
  - CPUID/核心数、`GenuineIntel` 检查、`rdmsr/wrmsr` 绕过；
  - `IOPCIFamily` 10-bit tag 修复（26.0+）；
  - `thread_invoke/thread_dispatch` 非单调时间 panic（26.4+ 条目）；
  - PAT/MTRR 修复（15.0+）。
- `Booter → Quirks`：`AvoidRuntimeDefrag`、`DevirtualiseMmio`、`EnableSafeModeSlide`、`ProvideCustomSlide`、`RebuildAppleMemoryMap`、`SetupVirtualMap`、`SyncRuntimePermissions` 启用；`ResizeAppleGpuBars=-1`。未添加参考仓库的 MMIO 白名单（那是针对其机型的地址）。
- `Kernel → Quirks`：`CustomSMBIOSGuid`、`DisableIoMapper`、`DisableLinkeditJettison`、`LapicKernelPanic`、`ProvideCurrentCpuInfo`、`SetApfsTrimTimeout=-1` 启用；`PanicNoKextDump=false` 以便首轮排查看到 kext 信息。
- `UEFI → Quirks`：`ReleaseUsbOwnership=true`、`RequestBootVarRouting=true`。

## 6. NVRAM

`boot-args`：

```text
-v keepsyms=1 debug=0x100 -vi2c-force-polling
```

- `-v keepsyms=1 debug=0x100`：首轮排查必须保留；
- `-vi2c-force-polling`：让 VoodooI2C 走轮询，降低本机 GPIO 中断不确定性；若实机触摸板异常，可先去掉该项对照；
- 不包含 `revpatch`、`amfi=0x80`、`-amfipassbeta`、`phxdebug=1`、`alcid=...`。

`csr-active-config = 00000000`，即 Recovery 阶段保持默认 SIP；`SecureBootModel=Disabled`。等安装完成、进入 nullarc 阶段时，再按 nullarc 的要求评估是否调整 SIP。NVRAM 中不再注入 `revcpu`、`revcpuname`、`revpatch`。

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
