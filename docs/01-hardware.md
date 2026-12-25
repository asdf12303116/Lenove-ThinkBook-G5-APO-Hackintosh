# 硬件摘要

完整脱敏数据见 [../hwinfo/hardware.yaml](../hwinfo/hardware.yaml)。原始导出文件含机器序列号、UUID、MAC，不进入仓库。

| 模块 | 本机信息 | 与当前配置的关系 |
| --- | --- | --- |
| 机型 | Lenovo ThinkBook 16 G5+ APO，21J2 | 参考仓库仅用于对比，不直接套用其 EFI |
| 固件 | MFCN38WW（2026-01-13），UEFI，TPM 2.0 | 导出时 Secure Boot/HVCI 开启，实机需关闭 Secure Boot |
| CPU | AMD Ryzen 7 7840H，8C/16T，Zen 4 Phoenix | 需要 AMD_Vanilla 内核补丁和 `SSDT-CPUR` |
| 内存 | 32 GiB LPDDR5-6400 | 无需额外内存补丁 |
| 核显 | Radeon 780M `1002:15BF`，UMA 4096 MiB（BIOS 默认 4 GB） | 本阶段保持 BIOS 默认值，只用固件帧缓冲；后续接 nullarc |
| 屏幕 | 16" 2560x1600 120Hz eDP（LEN160WQ） | Recovery 阶段依赖 OpenCore 控制台/GOP |
| NVMe | UMIS RPEYJ1T24MKN2QWY 1TB，PCIe 4.0 x4 | 本阶段不加载 NVMeFix，使用原生 `IONVMeFamily`；不写入内置盘 |
| 有线网卡 | Realtek RTL8168 `10EC:8168` | 启用 RealtekRTL8111，便于 Recovery 联网安装 |
| 无线网卡 | MediaTek MT7921 `14C3:7961` | 机器当前 EFI 加载 AirportMtkWlan 2.4.7；Wi-Fi `en1` 活动。该 Kext 已同步到 daily 模板，Recovery 模板不包含它。蓝牙未验证 |
| 音频 | AMD AZAL `1022:15e3` + Realtek ALC257（`10EC:0257`，subsystem `17aa3c0a`） | daily 加入 `SimpleHDA.kext`（1.0.3，恢复 AppleHDA），AZAL 注入 `layout-id=11`；待重启验证，Generic 后备 `-shdavd` |
| 键盘 | PS/2 内置键盘 | `VoodooPS2Controller` 仅启用键盘插件 |
| 触摸板 | I2C HID，`PNP0C50`，候选 `ELAN06FA`/`SYNA2BA6`/`CIRQ1080`，地址 `0x15` 或 `0x2C` | `VoodooI2C` + `VoodooI2CHID`，按 `PNP0C50` 匹配，XOSI 协助枚举。旧版日志出现过 `SYNA2BA6`，当前配置在 Recovery 中可操作 |
| 触摸屏 | 未在导出信息或 DSDT 中发现 | 不在本阶段范围 |
| 嵌入式控制器 | `PCI0.LPC0.EC0`（`PNP0C09`） | 保留硬件控制器，另为 Darwin 提供 `EC`（`ACID0001`）兼容节点 |
| USB | ACPI 中 XHC0–XHC4 | 先验证原生 USB-A 口和 U 盘稳定性，再做端口映射 |

## 已知限制

- MT7921 Wi-Fi 已实测；蓝牙和睡眠尚未验证。ALC257 声卡已加入 `SimpleHDA.kext`（layout 11），电池已加入 `SMCBatteryManager.kext` + `ECEnabler.kext`，两项均待重启验证。
- 780M 在 macOS 下没有原生驱动；本阶段不加载 nullarc，避免 GPU 驱动问题干扰 Recovery 引导排查。
- 硬件信息导出时启用了 Hyper-V/HVCI，但 ACPI 表由本机固件提供；实机安装时应在裸机固件环境启动。
