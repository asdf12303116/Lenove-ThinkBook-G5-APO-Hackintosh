# Ventoy 启动（A 模式：ExFatDxe + Recovery 放 exFAT）

目标：不额外划分 FAT32 分区，OpenCore 从 Ventoy 数据分区上的磁盘镜像启动，Recovery 留在 Ventoy 的 exFAT 数据分区。

## 原理

OpenCore 自身没有 exFAT 驱动，所以不能直接把 `EFI/` 放在 exFAT 分区里自举。A 模式用磁盘镜像把 `EFI/` 包成一个 ESP，OpenCore 从镜像内的 FAT ESP 启动：

```text
OpenCore-EFI.img（GPT + FAT ESP）
└── EFI/
    ├── BOOT/BOOTx64.efi
    └── OC/
        ├── Drivers/ExFatDxe.efi   ← 从镜像内的 FAT ESP 加载
        ├── config.plist
        ├── ACPI/
        └── Kexts/
```

Ventoy 主菜单选择这个 IMG 后：

1. OpenCore 从镜像内的 FAT ESP 启动；
2. 加载 `ExFatDxe.efi`；
3. `ExFatDxe` 让 OpenCore 能读取 Ventoy 的 exFAT 数据分区；
4. OpenCore 扫描到同一分区根目录的 `com.apple.recovery.boot`；
5. 选择 Recovery 启动。

## 1. 构建默认镜像：GPT + FAT16

```bash
python3 tools/fetch_deps.py
IASL=iasl python3 tools/build_efi.py
python3 tools/personalize.py
python3 tools/make_ventoy_img.py
```

默认使用 espack 生成 **GPT + FAT16** 镜像：

```text
build/OpenCore-EFI.img
```

- ESP 卷标：`OCEFI`
- 额外预留：128 MiB
- 总大小约 142 MiB（加入 OpenCanopy 主题资源后）
- 依赖：`espack`（已由 `fetch_deps.py` 下载）

espack 只能生成 FAT12/FAT16，不能生成 FAT32。之前默认的 `-e 16` 会生成 FAT12；现在默认 `-e 128`，明确生成 FAT16。

## 2. 备用镜像：GPT + FAT32

如果默认 FAT16 镜像仍然报 `No bootfile found for UEFI`，再生成 FAT32 备用镜像：

```bash
# 先安装构建依赖
sudo apt install dosfstools mtools gdisk

python3 tools/make_ventoy_img.py --fat32
```

输出：

```text
build/OpenCore-EFI-fat32.img
```

- 分区表：GPT
- 文件系统：FAT32，4 KiB 簇
- 分区大小：260 MiB
- 卷标：`OCEFI`
- 总大小约 262 MiB

FAT32 镜像由 `mkfs.vfat`、`mcopy`、`sgdisk` 组装，不经过 espack。Windows 下可在 WSL 中执行，并安装对应工具。

## 3. 获取 Recovery

```bash
python3 .cache/deps/opencore/Utilities/macrecovery/macrecovery.py \
  -b Mac-E1008331FDC96864 \
  -m 00000000000000000 \
  -os latest \
  -o build/recovery/com.apple.recovery.boot \
  download
```

得到：

```text
build/recovery/com.apple.recovery.boot/
├── BaseSystem.dmg
└── BaseSystem.chunklist
```

## 4. 复制到 Ventoy 数据分区

把镜像和 Recovery 放到 Ventoy 数据分区（exFAT）根目录：

```text
Ventoy 数据分区（exFAT）
├── OpenCore-EFI.img                 ← 默认先测这个
├── OpenCore-EFI-fat32.img           ← 默认失败再测这个
├── com.apple.recovery.boot/
│   ├── BaseSystem.dmg
│   └── BaseSystem.chunklist
└── ...其它 ISO/IMG
```

两个镜像只需要放一个测试，不必同时放。

## 5. 启动

- BIOS 关闭 Secure Boot；
- 启动 U 盘时选择 UEFI 模式的 Ventoy；
- 先选择 `OpenCore-EFI.img`（GPT + FAT16）；
- 若报 `No bootfile found for UEFI`，再选择 `OpenCore-EFI-fat32.img`（GPT + FAT32）；
- 进入 OpenCanopy 图形 Picker 后应能看到 Recovery 图标/条目；
- 首次进入 Picker 可执行一次 `Reset NVRAM`；
- 如果看不到 Recovery，先用 `UEFI Shell` 的 `map -r` 检查 exFAT 卷，再用 B 模式 `OpenCore-Recovery.img` 对照。

## 6. 日志

OpenCore 的文件日志仍然写入它自己启动的 FAT ESP，也就是镜像内部，**不会写到 exFAT 分区**。

- 如果 Ventoy 以可写 vdisk 模式映射镜像，`opencore-*.txt` 会写进镜像；
- 启动结束后把镜像复制出来，在 Linux 上 `losetup -Pf` + `mount`，或 Windows 用 DiskGenius/OSFMount 查看 ESP 分区根目录；
- 如果 Ventoy 使用只读/memdisk 映射，日志文件不会生成，首轮以屏幕照片为准；
- 建议保留一份干净镜像，测试后重新生成或复制。

## 7. 两者都失败时

如果 GPT + FAT16 和 GPT + FAT32 都报同样的 `No bootfile found for UEFI`，说明该机固件/当前 Ventoy 版本不能正常映射这种 espack/IMG 虚拟磁盘。此时不再使用 Ventoy 的 IMG 模式，改为：

- 在 Ventoy U 盘上准备一个**真实 GPT FAT32 分区**（或单独的 FAT32 分区）；
- 把 `build/EFI` 直接放到该分区；
- 用 Ventoy F6 自定义菜单或固件启动菜单直接启动该分区；
- Recovery 仍放 Ventoy exFAT 分区，由 `ExFatDxe.efi` 读取。

## 8. B 模式（可选全量镜像）

如果想让 Recovery 不依赖 `ExFatDxe` 读取外部 exFAT，可以把 Recovery 一起打进镜像：

```bash
python3 tools/make_ventoy_img.py --with-recovery
```

输出 `build/OpenCore-Recovery.img`（GPT + FAT16，额外 1024 MiB）。也可以加 `--fat32 --with-recovery` 生成 FAT32 版本（分区默认 2048 MiB）。

## 注意事项

- `ExFatDxe.efi` 来自 Acidanthera `OcBinaryData`，是 Apple Boot Camp 相关的 exFAT 驱动，不在 OpenCore 官方发布包内；版本和 SHA256 已固定在 `versions.lock.json`；
- 必须关闭 Secure Boot；
- A 模式尚未实机验证；默认先测 FAT16，再测 FAT32；
- 不要在 Ventoy 数据分区放多个 `com.apple.recovery.boot`，否则 OpenCore 可能显示多个 Recovery 条目。
