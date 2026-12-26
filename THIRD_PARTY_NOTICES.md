# 第三方组件与来源说明

本仓库的 EFI 和本地构建依赖来自以下上游项目；版本、URL、SHA256 固定在 `versions.lock.json`，由 `tools/fetch_deps.py` 下载到 `.cache/deps/`。各上游发布包内保留其原始许可证/版权文件。

| 组件 | 来源 | 许可证/说明 |
| --- | --- | --- |
| OpenCore 1.0.8 | https://github.com/acidanthera/OpenCorePkg | BSD-3-Clause；发布包内含许可证文件 |
| Lilu 1.7.2 | https://github.com/acidanthera/Lilu | BSD-3-Clause |
| Lilu 1.7.2 DEBUG | https://github.com/acidanthera/Lilu/releases/tag/1.7.2 | 同上；仅作本地编译 NMTrust/SMCPhxSensor 的插件 SDK |
| VirtualSMC 1.3.8 / SMCBatteryManager | https://github.com/acidanthera/VirtualSMC | BSD-3-Clause |
| VirtualSMC 1.3.8 DEBUG | https://github.com/acidanthera/VirtualSMC/releases/tag/1.3.8 | 同上；仅作 SMCPhxSensor 构建 SDK |
| MacKernelSDK (`3f750085…`) | https://github.com/acidanthera/MacKernelSDK | Apple Public Source License 2.0（随包 `LICENSE.txt`）；本地编译 kext 所需 |
| AMFIPass 1.4.1 | https://github.com/dhinakg/AMFIPass（OCLP payload 分发） | 仅 Recovery profile 使用；原发布包未附独立许可证文件 |
| RestrictEvents 1.1.6 | https://github.com/acidanthera/RestrictEvents | BSD-3-Clause |
| ForgedInvariant 1.5.0 | https://github.com/ChefKissInc/ForgedInvariant | ChefKiss Open Knowledge License |
| VoodooPS2Controller 2.3.7 | https://github.com/acidanthera/VoodooPS2 | Apple Public Source License 2.0 |
| VoodooI2C 2.9.1（含 VoodooI2CHID） | https://github.com/VoodooI2C/VoodooI2C | GPL-3.0（发布包内含许可证文件） |
| RealtekRTL8111 3.0.0 | https://github.com/Mieze/RTL8111_driver_for_OS_X | GPL-2.0 |
| SimpleHDA 1.0.3 | https://github.com/laobamac/SimpleHDA | 包含第三方 Apple/AppleALC/VoodooHDA/Lilu 组件；发布包内 `NOTICE.md` 与 `Licenses/` 保留原始许可 |
| ECEnabler 1.0.6 | https://github.com/averycblack/ECEnabler | 发布包内保留原始许可 |
| BrightnessKeys 1.0.3 | https://github.com/acidanthera/BrightnessKeys | BSD-3-Clause |
| AirportMtkWlan 2.4.7 | https://github.com/Arxusion/AirportMtkWlan/releases/tag/v2.4.7（`AirportMtkWlan-Tahoe-WiFi-v2.4.7.zip`） | GPL-3.0；官方 Tahoe WiFi-only 发布资产，由 `fetch_deps.py` 校验并解压到 `.cache/deps/airportmtkwlan/`；此前机器上通过 pkg/本地副本安装，仓库构建统一改用官方资产 |
| OcBinaryData `c97da35b` | https://github.com/acidanthera/OcBinaryData | `ExFatDxe.efi` 及 OpenCanopy 主题/字体资源 |
| espack 1.2 | https://github.com/ventoy/espack | GPL-2.0 |
| Debian `firmware-amd-graphics 20261124-1` | https://deb.debian.org/debian/pool/non-free-firmware/f/firmware-nonfree/firmware-amd-graphics_20261124-1_all.deb | 9 个 AMD 启动固件 + `vcn_4_0_2.bin`；许可/版权说明随包提取为 `build/firmware/copyright.txt` |
| nullarc（本地分支子模块） | https://github.com/asdf12303116/nullarc（`fix/display-hidpi-backlight-wake`） | 原始代码 MIT 或 GPL-2.0-only；NullMoth 派生组件为 PolyForm Noncommercial 1.0.0，详见子模块内 `LICENSE`、`LICENSES/`、`THIRD_PARTY_NOTICES.md`；包含本地维护的 NMTrust、PhxBringup、PhxCPPC、SMCPhxSensor、PhxAccel 等源码 |
| WujieXhciIntx 1.0.0 | https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh（commit `1ad2513d…`） | MIT；源码位于 `src/kexts/WujieXhciIntx/` |
| AppleMCEReporterDisabler 1.2 | https://github.com/acidanthera/bugtracker/issues/424（附件 `https://github.com/acidanthera/bugtracker/files/3703498/AppleMCEReporterDisabler.kext.zip`，XLNC） | codeless kext；由 `fetch_deps.py` 下载并过滤 `__MACOSX` 元数据到 `.cache/deps/applemcereporterdisabler/` |
| phx-vcnstage（本地实现） | 本地同步 selector-125 工具；源码在 `src/tools/phx-vcnstage/` | nullarc 上游未跟踪源码/二进制（`tools/phxctl/vcnboot.cpp` 不是等价替代），按项目本地代码维护 |
| Vulkan-Headers (`b32b336a…`) | https://github.com/KhronosGroup/Vulkan-Headers | Apache-2.0；本地编译 `NVMTLDriver` 主二进制所需头文件，由 `fetch_deps.py` 校验到 `.cache/deps/vulkan_headers/` |

## 配置与补丁参考

- AMD 内核补丁：AMD-OSX/AMD_Vanilla 及以下仓库在 `0622d824c0b81c2d10627d41cfab9aac34152242` 的配置整理：
  - https://github.com/YYY887/Lenovo-Xiaoxin-Pro14-AHP9-Hackintosh
- 平台与输入设备思路参考：
  - https://github.com/iicto/Lecoo-N155A-2025-AMD-Hackintosh
- GPU 后续方案：
  - https://github.com/AgnoyZ/nullarc

参考仓库的配置仅用于核对补丁和硬件行为；本仓库的 ACPI 补丁和 kext 集合均按本机 DSDT 与本阶段目标重新取舍，没有直接复制其 EFI。

## 许可证管理

仓库不再单独维护根目录 `LICENSES/` 副本；许可证文本随对应上游包保存在 `.cache/deps/`（构建缓存，不提交）。若升级依赖或实际分发构建产物，请一并保留对应上游包内的许可证/版权文件，并更新本说明。
