# Ventoy 启动（A 模式：ExFatDxe + Recovery 放 exFAT）

目标：不额外划分 FAT32 分区，OpenCore 从 Ventoy 数据分区上的磁盘镜像启动，Recovery 留在 Ventoy 的 exFAT 数据分区。

## 原理

OpenCore 自身没有 exFAT 驱动，所以不能直接把 `EFI/` 放在 exFAT 分区里自举。A 模式用磁盘镜像把 `EFI/` 包成一个 ESP，OpenCore 从镜像内的 FAT ESP 启动：

```text
OpenCore-EFI.img（GPT + FAT16 ESP）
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

## 1. 构建镜像：GPT + FAT16

下列命令用于首次构建。已有个人 EFI 时先按[更新说明](06-update.md)同步配置并备份旧镜像，再运行最后一条打包命令。

```bash
git submodule update --init --recursive
python3 tools/fetch_deps.py
python3 tools/build_kexts.py
IASL=/usr/local/bin/iasl python3 tools/build_efi.py
python3 tools/personalize.py --profile recovery   # 输出 build/EFI-recovery
python3 tools/make_ventoy_img.py                  # 默认打包 recovery profile
```

使用 espack 生成 **GPT + FAT16** 镜像（默认 `recovery` profile）：

```text
build/OpenCore-EFI.img
```

- ESP 卷标：`OCEFI`
- 额外预留：128 MiB
- 总大小约 143 MiB（含 OpenCanopy 主题资源）
- 依赖：`espack`（已由 `fetch_deps.py` 下载）

espack 只能生成 FAT12/FAT16，不能生成 FAT32。之前默认的 `-e 16` 会生成 FAT12；现在默认 `-e 128`，明确生成 FAT16。旧版镜像已通过 Ventoy 启动进入图形化 Picker。新配置的实测状态见[实机记录](bringup-log.md)。

## 2. 获取 Recovery

```bash
python3 .cache/tools/macrecovery.py \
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

## 3. 复制到 Ventoy 数据分区

把镜像和 Recovery 放到 Ventoy 数据分区（exFAT）根目录：

```text
Ventoy 数据分区（exFAT）
├── OpenCore-EFI.img
├── com.apple.recovery.boot/
│   ├── BaseSystem.dmg
│   └── BaseSystem.chunklist
└── ...其它 ISO/IMG
```

## 4. 启动

- BIOS 关闭 Secure Boot；
- 启动 U 盘时选择 UEFI 模式的 Ventoy；
- 选择 `OpenCore-EFI.img`；
- 进入 OpenCanopy 图形 Picker 后应能看到 Recovery 图标/条目；
- 首次进入 Picker 可执行一次 `Reset NVRAM`；
- 如果看不到 Recovery，先用 `UEFI Shell` 的 `map -r` 检查 exFAT 卷和 `com.apple.recovery.boot`。

## 5. 日志

OpenCore 的文件日志仍然写入它自己启动的 FAT ESP，也就是镜像内部，**不会写到 exFAT 分区**。

- 如果 Ventoy 以可写 vdisk 模式映射镜像，`opencore-*.txt` 会写进镜像；
- 启动结束后把镜像复制出来，在 Linux 上 `losetup -Pf` + `mount`，或 Windows 用 DiskGenius/OSFMount 查看 ESP 分区根目录；
- 如果 Ventoy 使用只读/memdisk 映射，日志文件不会生成，首轮以屏幕照片为准；
- 建议保留一份干净镜像，测试后重新生成或复制。

## 注意事项

- `ExFatDxe.efi` 来自 Acidanthera `OcBinaryData`，是 Apple Boot Camp 相关的 exFAT 驱动，不在 OpenCore 官方发布包内；版本和 SHA256 已固定在 `versions.lock.json`；
- 必须关闭 Secure Boot；
- 不要在 Ventoy 数据分区放多个 `com.apple.recovery.boot`，否则 OpenCore 可能显示多个 Recovery 条目。
