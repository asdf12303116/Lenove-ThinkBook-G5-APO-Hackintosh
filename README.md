# ThinkBook 16 G5+ APO (21J2) Hackintosh

本仓库记录 **Lenovo ThinkBook 16 G5+ APO（Ryzen 7 7840H / Radeon 780M）** 的 OpenCore 配置、ACPI 分析和排查文档。

当前目标是：**从 USB 启动 OpenCore，进入 macOS Recovery，并具备可用的 USB、内置键盘、I2C 触摸板和有线上网能力，便于后续安装和故障恢复。**

> 状态：配置、ACPI 源文件和文档已完成静态构建并通过 `ocvalidate 1.0.8`；**尚未在本机实机启动验证**。请按 [docs/05-testing.md](docs/05-testing.md) 逐项记录结果。

## 当前配置

| 项目 | 值 |
| --- | --- |
| OpenCore | 1.0.8，OpenCanopy 图形 Picker（`Acidanthera\Chardonnay`） |
| 目标 macOS | 26.7.2 (25G332)，与 nullarc v0.12.0 基线对齐 |
| SMBIOS | MacBookPro16,1（模板中为空，构建时本地生成） |
| CPU | AMD Ryzen 7 7840H（8C/16T，Zen 4） |
| GPU | Radeon 780M `1002:15BF`，本阶段**不加载** nullarc 内核驱动 |
| 输入 | 内置 PS/2 键盘、`PNP0C50` I2C HID 触摸板、USB 键鼠 |
| 网络 | 仅启用 Realtek RTL8168 有线网卡；MT7921 无线暂不支持 |
| 存储 | 不加载 NVMeFix，使用原生 `IONVMeFamily`；不修改内置盘 EFI |

本阶段**不启用**：声卡、Wi-Fi/蓝牙、电池、触控板手势以外的精密调校、睡眠、780M 图形加速。GPU 后续使用 [AgnoyZ/nullarc](https://github.com/AgnoyZ/nullarc)，接入步骤见 [docs/07-nullarc.md](docs/07-nullarc.md)。

## 快速开始

### 1. 构建

依赖：Python 3、`unzip`、`iasl`（Debian/Ubuntu 的 `acpica-tools` 包）。

```bash
sudo apt install acpica-tools unzip   # 已安装可跳过
python3 tools/fetch_deps.py           # 下载并校验上游发布包
python3 tools/build_efi.py            # 编译 ACPI、组装 EFI/ 模板
python3 tools/personalize.py          # 生成唯一 SMBIOS，输出 build/EFI
./tools/validate.sh                   # ACPI 编译 + ocvalidate + 引用检查
```

`build/EFI` 是最终写入 U 盘的目录。**`build/` 和 `SMBIOS.txt` 含个人机器标识，已被忽略，不要提交或公开分享。** 仓库根目录的 `EFI/` 是脱敏模板，其中 SMBIOS 字段为空，不建议直接用于日常启动。

### 2. 准备 Recovery 介质

**普通 FAT32 U 盘**：在根目录放置：

```text
/EFI/                         ← 复制 build/EFI 的内容
/com.apple.recovery.boot/     ← BaseSystem.dmg 与 BaseSystem.chunklist
```

**Ventoy（A 模式，推荐）**：

```bash
python3 tools/make_ventoy_img.py
```

默认生成 **GPT + FAT16** 镜像 `build/OpenCore-EFI.img`（额外预留 128 MiB，约 142 MiB）。把它和 `com.apple.recovery.boot/` 一起放到 Ventoy exFAT 数据分区根目录，从 Ventoy 主菜单选择 `OpenCore-EFI.img`。该镜像通过 `ExFatDxe.efi` 读取 exFAT 上的 Recovery。

如果仍报 `No bootfile found for UEFI`，再生成 GPT + FAT32 备用镜像（需要 `dosfstools`、`mtools`、`gdisk`）：

```bash
python3 tools/make_ventoy_img.py --fat32
```

输出 `build/OpenCore-EFI-fat32.img`。详见 [docs/08-ventoy.md](docs/08-ventoy.md)。

下载 Recovery 镜像（使用 OpenCore 1.0.8 自带的 macrecovery）：

```bash
python3 .cache/deps/opencore/Utilities/macrecovery/macrecovery.py \
  -b Mac-E1008331FDC96864 -m 00000000000000000 -os latest \
  -o build/recovery/com.apple.recovery.boot download
```

`macrecovery` 可能因 Apple 服务限流失败，重试即可；它下载的是当前可用的 26.x Recovery，不保证恰好为 26.7.2。若版本不同，需要同步复核 AMD 补丁的 `MaxKernel` 并记录到 `versions.lock.json`。

### 3. BIOS 与启动

- 关闭 `Secure Boot`、`Fast Boot`；
- `UMA Frame Buffer Size` 若能设置，先保持/设为 **1 GB** 并记录原值；
- 从原生 USB-A 口启动 U 盘，首次进入 Picker 先执行一次 `Reset NVRAM`；
- 选择 Recovery 条目，按 [docs/05-testing.md](docs/05-testing.md) 的四个门槛验证；
- **不要先覆盖内置盘 ESP 或删除 Windows 启动项。**

## 目录

```text
hwinfo/
  hardware.yaml              脱敏硬件摘要
  acpi/original/*.dsl        原始 DSDT/SSDT 反编译结果
  acpi/tables.csv            表头信息与 SHA256
src/
  acpi/*.dsl                 自写 SSDT 源
  oc/config.plist            OpenCore 配置模板
  kexts/                     无二进制的 codeless kext
EFI/                         脱敏 OpenCore 模板（生成物）
tools/                       下载、构建、生成 SMBIOS、校验
versions.lock.json           上游版本、URL、SHA256
docs/                        硬件、ACPI、启动、输入、测试、更新、nullarc、Ventoy
LICENSES/                    第三方许可证
```

## 已做的关键判断

- **没有添加 `SSDT-EC`**：本机原生 `_SB.PCI0.LPC0.EC0` 已是 `PNP0C09` 且 `_STA=0x0F`，不重复伪造 EC。
- **没有照搬 HPET/RTC/TIMR rename**：本机 DSDT 已通过 `HPEN` 和 `OSTB` 协调 HPET/RTC 资源，XOSI 生效后 HPET 正常启用。
- **添加 `SSDT-XOSI` 并仅对 DSDT 做 `_OSI -> XOSI`**：本机触摸板候选设备（`TPD0/4/5/6/7/8`）的 `_STA` 都要求 `TPOS >= 0x60`，默认 Darwin 下 `TPOS=0`，设备会被隐藏。
- **没有加载 `PhxBringup`、`AMFIPass`、`amfi=0x80`**：这些属于后续 nullarc 阶段，先隔离变量确保 Recovery 能进。

详细依据见 [docs/02-acpi.md](docs/02-acpi.md)、[docs/03-boot.md](docs/03-boot.md) 和 [docs/04-input.md](docs/04-input.md)。

## 安全与隐私

- 原始 `hwinfo/acpidump/*.dat`、`hwinfo/DESKTOP-*.YAML`、HTML 报告含序列号/UUID/MAC，仅留在本地且被 `.gitignore` 忽略；
- 提交前检查 `git status`，不要把 `build/`、日志、`SysReport` 或 `SMBIOS.txt` 加入版本库；
- 实机失败时先恢复上一版可用 EFI，再改配置，每轮只动一个变量。
