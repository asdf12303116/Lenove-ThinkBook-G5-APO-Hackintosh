# Ventoy 启动（A 模式：ExFatDxe + Recovery 放 exFAT）

目标：不额外划分 FAT32 分区，OpenCore 从 Ventoy 数据分区上的 `OpenCore-EFI.img` 启动，Recovery 留在 Ventoy 的 exFAT 数据分区。

## 原理

OpenCore 自身没有 exFAT 驱动，所以不能直接把 `EFI/` 放在 exFAT 分区里自举。A 模式用 espack 把 `EFI/` 打包成一个小型 ESP 磁盘镜像：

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

## 1. 构建 EFI 镜像

```bash
python3 tools/fetch_deps.py
IASL=iasl python3 tools/build_efi.py
python3 tools/personalize.py
python3 tools/make_ventoy_img.py
```

输出：

```text
build/OpenCore-EFI.img
```

默认约 20–30 MiB，GPT 分区表，ESP 卷标 `OCEFI`，额外预留 16 MiB。

如果 Ventoy 对该 GPT 镜像启动异常，可以生成 MBR 版本做对照：

```bash
python3 tools/make_ventoy_img.py --mbr --output build/OpenCore-EFI-mbr.img
```

## 2. 获取 Recovery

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

## 3. 复制到 Ventoy 数据分区

把下面两项放到 Ventoy 数据分区（exFAT）根目录：

```text
/OpenCore-EFI.img
/com.apple.recovery.boot/BaseSystem.dmg
/com.apple.recovery.boot/BaseSystem.chunklist
```

最终结构：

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
- 在 Ventoy 主菜单选择 `OpenCore-EFI.img`；
- 进入 OpenCore Picker 后应能看到 Recovery 条目；
- 首次进入 Picker 可执行一次 `Reset NVRAM`。

## 5. 日志

OpenCore 的文件日志仍然写入它自己启动的 FAT ESP，也就是 `OpenCore-EFI.img` 内部，**不会写到 exFAT 分区**。

- 如果 Ventoy 以可写 vdisk 模式映射镜像，`opencore-*.txt` 会写进镜像；
- 启动结束后把 `OpenCore-EFI.img` 复制出来，在 Linux 上 `losetup -Pf` + `mount`，或 Windows 用 DiskGenius/OSFMount 查看 ESP 分区根目录；
- 如果 Ventoy 使用只读/memdisk 映射，日志文件不会生成，首轮以屏幕照片为准；
- 建议保留一份干净镜像，测试后重新生成或复制。

## 6. A 模式失败时的回退：B 模式

如果 OpenCore 能启动但看不到 exFAT 分区上的 Recovery，先把 Recovery 打进镜像验证：

```bash
python3 tools/make_ventoy_img.py --with-recovery
```

输出：

```text
build/OpenCore-Recovery.img
```

把 `OpenCore-Recovery.img` 放到 Ventoy 数据分区，选择它启动；此时 Recovery 在镜像内部的 FAT ESP，不再依赖 `ExFatDxe` 读取外部 exFAT。该镜像约 1–2 GB。

## 注意事项

- `ExFatDxe.efi` 来自 Acidanthera `OcBinaryData`，是 Apple Boot Camp 相关的 exFAT 驱动，不在 OpenCore 官方发布包内；版本和 SHA256 已固定在 `versions.lock.json`；
- 必须关闭 Secure Boot；
- `ExFatDxe.efi` 和 Recovery 在 exFAT 上的组合尚未实机验证；A 模式失败时先用 B 模式确认 OpenCore 本身和 Recovery 文件没有问题；
- 不要在 Ventoy 数据分区放多个 `com.apple.recovery.boot`，否则 OpenCore 可能显示多个 Recovery 条目。
