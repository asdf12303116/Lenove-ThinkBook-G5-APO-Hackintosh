# 第三方组件与来源说明

本仓库的 EFI 二进制来自以下上游项目的公开 Release，版本和 SHA256 固定在 `versions.lock.json`，许可证文本保存在 `LICENSES/`。

| 组件 | 来源 | 许可证 |
| --- | --- | --- |
| OpenCore 1.0.8 | https://github.com/acidanthera/OpenCorePkg | BSD-3-Clause（`LICENSES/OpenCorePkg.txt`） |
| Lilu 1.7.2 | https://github.com/acidanthera/Lilu | BSD-3-Clause（`LICENSES/Lilu.txt`） |
| VirtualSMC 1.3.8 | https://github.com/acidanthera/VirtualSMC | BSD-3-Clause（`LICENSES/VirtualSMC.txt`） |
| AMFIPass 1.4.1 | https://github.com/dhinakg/AMFIPass（OCLP payload 分发） | 见 `LICENSES/AMFIPass.txt`；仅 Recovery 阶段使用 |
| RestrictEvents 1.1.6 | https://github.com/acidanthera/RestrictEvents | BSD-3-Clause（`LICENSES/RestrictEvents.txt`） |
| ForgedInvariant 1.5.0 | https://github.com/ChefKissInc/ForgedInvariant | 见 `LICENSES/ForgedInvariant.txt` |
| VoodooPS2Controller 2.3.7 | https://github.com/acidanthera/VoodooPS2 | 见 `LICENSES/VoodooPS2.txt` |
| VoodooI2C 2.9.1（含 VoodooI2CHID） | https://github.com/VoodooI2C/VoodooI2C | 见 `LICENSES/VoodooI2C.txt` |
| RealtekRTL8111 3.0.0 | https://github.com/Mieze/RTL8111_driver_for_OS_X | GPLv2（`LICENSES/RealtekRTL8111.txt`） |
| OcBinaryData c97da35b | https://github.com/acidanthera/OcBinaryData | Apple Boot Camp exFAT 驱动（`ExFatDxe.efi`）及 OpenCanopy 主题/字体资源；未附独立许可证文件（`LICENSES/ExFatDxe.txt`） |
| espack 1.2 | https://github.com/ventoy/espack | GPLv2（`LICENSES/espack.txt`） |
| AppleMCEReporterDisabler 1.2 | 社区 codeless kext（XLNC），Info.plist 参考公开配置 | 原说明见 `src/kexts/.../Info.plist` |
| WujieXhciIntx 1.0.0 | https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh（commit `1ad2513d9c6e876b68393867e61caa4246232c00`）的 `src/WujieXhciIntx/` | MIT（`LICENSES/WujieXhciIntx.txt`），源码见 `src/kexts/WujieXhciIntx/` |

## 配置与补丁参考

- AMD 内核补丁：AMD-OSX/AMD_Vanilla 及以下仓库在 `0622d824c0b81c2d10627d41cfab9aac34152242` 的配置整理：
  - https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh
- 平台与输入设备思路参考：
  - https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh
- GPU 后续方案：
  - https://github.com/AgnoyZ/nullarc

参考仓库的配置仅用于核对补丁和硬件行为；本仓库的 ACPI 补丁和 kext 集合均按本机 DSDT 与本阶段目标重新取舍，没有直接复制其 EFI。

## 上游许可证文件

`LICENSES/` 下的文本来自对应上游仓库；若上游更新许可证，请在升级依赖时同步更新。
