# ThinkBook 16 G5+ APO (21J2) Hackintosh

本仓库记录 **Lenovo ThinkBook 16 G5+ APO（Ryzen 7 7840H / Radeon 780M）** 的 OpenCore 配置、ACPI 分析和排查文档。

**macOS 已完成安装和初始化，已从内置硬盘 EFI 独立启动进入桌面。** 三张 SSDT 配置在 Recovery 下验证键盘、触摸板和有线网络。机器当前 EFI 使用 daily profile（AirportMtkWlan 2.4.7 已同步到日常模板），Wi-Fi 接口 `en1` 活动并作为默认路由；Recovery 配置另存为 `src/oc/config.recovery.plist`。首次进入初始化向导时输入暂时无响应，重启后恢复。[实机记录](docs/bringup-log.md)

桌面实测内屏为 2560×1600，有线网络以千兆全双工连接。内置 EFI 的 nullarc v0.13.0 PhxBringup、PhxAccel、SMCPhxSensor 和 NMTrust 已通过重启验证，780M 识别为 4 GB。V2 启动状态为 `phx-startup=31`、`phx-boot-state=2`，运行时 NMTrust 为 8 个唯一 CDHash。[实机记录](docs/bringup-log.md)

## 当前配置

| 项目 | 值 |
| --- | --- |
| OpenCore | 1.0.8，OpenCanopy 图形 Picker（`Acidanthera\Chardonnay`） |
| 当前 Recovery | macOS Tahoe 26.6.2 (25G83)，Darwin 25.6.0 |
| 已安装系统 | macOS Tahoe 26.7.5 (25G450)，Darwin 25.6.0 |
| SMBIOS | MacBookPro16,1（模板中为空，构建时本地生成） |
| CPU | AMD Ryzen 7 7840H（8C/16T，Zen 4） |
| GPU | Radeon 780M `1002:15BF`，PhxBringup、PhxAccel、SMCPhxSensor 已加载，V2 claim 已完成 |
| 输入 | 内置 PS/2 键盘、`PNP0C50` I2C HID 触摸板、USB 键鼠 |
| 网络 | Realtek RTL8168 有线网卡可用；MT7921 通过 AirportMtkWlan 2.4.7 提供活动的 Wi-Fi 接口 `en1` |
| 存储 | 原生 `IONVMeFamily`，OpenCore 已安装至内置 ESP |

内置 EFI 已禁用引起重启 panic 的 `AirportMtkBtFw.kext` 及配套的 `AirportMtkBtPatcher.kext`，这两个 kext 及其配置条目已从日常 ESP 和模板中清理；蓝牙保持禁用，重启后配置稳定。电池、触控板精细调校和睡眠仍待验证。780M V2 claim 已完成。目标机上的系统侧 nullarc 文件集中在 `~/gpu`；日常安装来源、本地修改和目录映射见 [部署目录](docs/09-deployment.md) 与 [nullarc 说明](docs/07-nullarc.md)。

## 仓库结构

```text
src/                               # 可编辑源和本地构建输入
  acpi/*.dsl                       # 自写 SSDT 源
  oc/config.plist                  # OpenCore daily 配置源（脱敏）
  oc/config.recovery.plist         # OpenCore Recovery 配置源（脱敏）
  kexts/WujieXhciIntx/             # 仓库内本地 kext 源码
  kexts/nullarc/                   # nullarc git submodule（自己的 fix/display-hidpi-backlight-wake 分支）
  tools/phx-vcnstage/              # 本地 selector-125 staging 工具源码
  startup/                         # phx_v2_startup 本地补丁与启动配置模板
  deploy/                          # NullArc 部署配置模板（LaunchDaemon/Preferences/allow-list）
templates/EFI/                     # 脱敏静态模板骨架（BOOT、OpenCore、Drivers、Tools、Resources）
tools/                             # 下载、构建 kext/NVMTL/EFI、部署、个性化、校验、Ventoy 镜像
hwinfo/                            # 脱敏硬件摘要与原始 ACPI 反编译
docs/                              # 硬件、ACPI、启动、输入、测试、部署、nullarc
versions.lock.json                 # 上游依赖版本、URL、SHA256
build/                             # 所有生成物（gitignored）
  kexts/                           # 本地编译/暂存 kext（含 --with-phxaccel）
  nvmtl/                           # --with-nvmtl 生成的 NVMTLDriver.bundle 与 manifest.json
  bin/                             # phx-vcnstage、phx_boot_bringup
  firmware/                        # AMD 启动固件与 vcn_4_0_2.bin
  runtime/                         # Nullarc 脚本与 startup 配置
  EFI/                             # daily 组装结果（personalize 后含个人 SMBIOS）
  EFI-recovery/                    # Recovery 组装结果
  OpenCore-EFI.img                 # Ventoy 镜像
```

`templates/EFI` 只保留脱敏静态骨架；ACPI、config、kext 均由 `tools/build_efi.py` 从 `src/`、`.cache/deps/`、`build/kexts/` 生成到 `build/EFI`。所有本地编译和生成物都留在 `build/` 与 `.cache/`，不提交到 Git。实际系统侧部署管理目录为 `~/gpu`：`tools/deploy.py stage` 生成 `~/gpu/payload`、`~/gpu/deploy/deploy.py` 和最新 `nullarc-ctl`（`~/gpu/tools/nullarc/`），ESP/EFI 不在此工具范围内。

## 快速开始

### 1. 首次构建

已有个人 EFI 时先备份。`personalize.py` 默认会重新生成个人身份，沿用原 SMBIOS 时见[更新说明](docs/06-update.md)。

依赖：Python 3、`unzip`、`patch`；本地编译 kext 需要 macOS 的 Xcode Command Line Tools（`clang`/`clang++`、`codesign`、`plutil`、`nm`、`dwarfdump`）；ACPI 编译需要 `iasl`（Debian/Ubuntu 的 `acpica-tools`，或 Homebrew `acpica`）。

```bash
git submodule update --init --recursive
python3 tools/fetch_deps.py
python3 tools/build_kexts.py --with-phxaccel --with-nvmtl
IASL=/usr/local/bin/iasl python3 tools/build_efi.py
python3 tools/personalize.py                       # daily → build/EFI
python3 tools/personalize.py --profile recovery    # Recovery → build/EFI-recovery
IASL=/usr/local/bin/iasl ./tools/validate.sh
python3 tools/deploy.py stage                      # → ~/gpu/payload、~/gpu/deploy、~/gpu/tools/nullarc
```

`fetch_deps.py` 会下载并校验上游 kext（含 AirportMtkWlan、AppleMCEReporterDisabler、SimpleHDA、BrightnessKeys 等）、MacKernelSDK、Lilu/VirtualSMC DEBUG SDK、`vulkan_headers`、官方 `nullarc_release_v0130` tarball 以及 Debian AMD 固件到 `.cache/deps/`；`build_kexts.py --with-phxaccel --with-nvmtl` 编译 `NMTrust`、`PhxBringup`、`PhxCPPC`、`SMCPhxSensor`、`WujieXhciIntx`、`phx-vcnstage`、`phx_boot_bringup`，并额外生成系统侧 `PhxAccel.kext` 与 `NVMTLDriver.bundle`（`build/nvmtl/`）；`build_efi.py` 从 `templates/EFI` 骨架、依赖和本地构建结果组装 `build/EFI`，并生成 `build/runtime`、`build/firmware`、`build/bin`。

系统侧部署统一使用 `~/gpu/deploy/deploy.py`（源码 `tools/deploy.py`）：`status`、sudo `check`、sudo `apply ... --apply`、sudo `rollback <backup> --apply`、`m2 trial`/`m2 accept`。`stage` 只管理 NullArc 系统侧 payload、工具与备份；ESP/EFI 仍需按[部署目录](docs/09-deployment.md)单独同步。

`build/EFI`（daily）是写入内置 ESP 的日常目录；`build/EFI-recovery` 用于 Recovery/Ventoy 介质。**`build/` 和 `SMBIOS*.txt` 含个人机器标识，已被忽略，不要提交或公开分享。**

### 2. 准备 Recovery 介质

**普通 FAT32 U 盘**：在根目录放置：

```text
/EFI/                         ← 复制 build/EFI-recovery 的内容（Recovery 介质）
/com.apple.recovery.boot/     ← BaseSystem.dmg 与 BaseSystem.chunklist
```

**Ventoy（A 模式，推荐）**：

```bash
python3 tools/personalize.py --profile recovery
python3 tools/make_ventoy_img.py      # 默认打包 build/EFI-recovery
```

默认生成 **GPT + FAT16** 镜像 `build/OpenCore-EFI.img`（额外预留 128 MiB，约 143 MiB）。把它和 `com.apple.recovery.boot/` 一起放到 Ventoy exFAT 数据分区根目录，从 Ventoy 主菜单选择 `OpenCore-EFI.img`。该镜像通过 `ExFatDxe.efi` 读取 exFAT 上的 Recovery；`--profile daily` 可改为打包 `build/EFI`。详见 [docs/08-ventoy.md](docs/08-ventoy.md)。

下载 Recovery 镜像（使用 OpenCore 1.0.8 自带的 macrecovery）：

```bash
python3 .cache/tools/macrecovery.py \
  -b Mac-E1008331FDC96864 -m 00000000000000000 -os latest \
  -o build/recovery/com.apple.recovery.boot download
```

`macrecovery` 可能因 Apple 服务限流失败，重试即可。当前本地 BaseSystem 元数据显示版本为 26.6.2（25G83），Darwin 25.6.0。下载后应检查 `SystemVersion.plist` 并同步更新 `versions.lock.json`；同方的 26.7.2 是参考机型版本，不是当前 Recovery 版本。

### 3. BIOS 与启动

- 关闭 `Secure Boot`、`Fast Boot`；
- `UMA Frame Buffer Size` 保持 BIOS 默认 **4 GB**；
- 从原生 USB-A 口启动 U 盘，首次进入 Picker 先执行一次 `Reset NVRAM`；
- 选择 Recovery 条目，先确认能否进入图形界面，记录方法见[测试说明](docs/05-testing.md)；
- **不要先覆盖内置盘 ESP 或删除 Windows 启动项。**

## 已做的关键判断

- 默认只加载 `SSDT-CPUR`、`SSDT-EC-USBX` 和 `SSDT-XOSI`，保留全部原厂表和 USB 根集线器。
- 保留硬件 `LPC0.EC0`（`PNP0C09`），另为 Darwin 提供 `LPC0.EC`（`ACID0001`）及 `USBX` 供电属性。
- 仅在 DSDT 中改名 `_OSI → XOSI`。Darwin 下额外响应 `Windows 2015`，使 `OSTP()` 设置触摸板所需的 `TPOS`。HPET 仍受 `HPEN` 与 `OSTB` 控制，沿用固件的 IRQ 分配。
- 当前 EFI 使用固件 GOP 提供启动画面，桌面使用通用帧缓冲 `IONDRVFramebuffer`。

详细依据见 [docs/02-acpi.md](docs/02-acpi.md)、[docs/03-boot.md](docs/03-boot.md) 和 [docs/04-input.md](docs/04-input.md)。

## 安全与隐私

- 原始 `hwinfo/acpidump/*.dat`、`hwinfo/DESKTOP-*.YAML`、HTML 报告含序列号/UUID/MAC，仅留在本地且被 `.gitignore` 忽略；
- 提交前检查 `git status`，不要把 `build/`、日志、`SysReport`、`SMBIOS*.txt` 或原始硬件导出加入版本库；
- 实机失败时先恢复上一版可用 EFI，记录启动进度和日志后再排查。
