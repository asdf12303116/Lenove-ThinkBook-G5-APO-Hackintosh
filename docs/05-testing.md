# 实机测试与排障

> 当前仓库只完成静态校验，以下步骤需要在本机执行。每轮只改一个变量，并记录到 [bringup-log.md](bringup-log.md)。

## 1. 准备

1. 备份目标机现有 ESP（或至少确认 Windows 启动项可恢复），准备第二个可启动 U 盘作为回退；
2. 生成个人 EFI：

   ```bash
   python3 tools/fetch_deps.py
   IASL=iasl python3 tools/build_efi.py
   python3 tools/personalize.py
   IASL=iasl ./tools/validate.sh
   ```

3. 准备 FAT32 U 盘，根目录结构：

   ```text
   /EFI/BOOT/BOOTx64.efi
   /EFI/OC/...
   /com.apple.recovery.boot/BaseSystem.dmg
   /com.apple.recovery.boot/BaseSystem.chunklist
   ```

   Recovery 镜像可用：

   ```bash
   python3 .cache/deps/opencore/Utilities/macrecovery/macrecovery.py \
     -b Mac-E1008331FDC96864 -m 00000000000000000 -os latest download
   ```

   将 `build/EFI` 的内容复制为 U 盘根目录的 `EFI`，不要复制 `build/` 目录本身。

   **或者使用 Ventoy A 模式**（详见 [08-ventoy.md](08-ventoy.md)）：

   ```bash
   python3 tools/make_ventoy_img.py
   ```

   默认生成 `build/OpenCore-EFI.img`（GPT + FAT16，额外 128 MiB）；如果报 `No bootfile found for UEFI`，再运行 `python3 tools/make_ventoy_img.py --fat32` 生成 `build/OpenCore-EFI-fat32.img`（GPT + FAT32）对照。把镜像和 `build/recovery/com.apple.recovery.boot` 复制到 Ventoy exFAT 数据分区根目录，从 Ventoy 主菜单选择对应镜像。该模式通过 `ExFatDxe.efi` 读取 exFAT 上的 Recovery，需要关闭 Secure Boot。

4. BIOS：关闭 Secure Boot、Fast Boot；记录 UMA Frame Buffer Size（如可设置，先设为 1 GB）；从原生 USB-A 口启动。

## 2. 验收门槛

### Gate 1：OpenCore Picker

- [ ] 固件启动菜单能看到 U 盘；
- [ ] 出现 OpenCore Picker，能看到 Recovery 条目、`Reset NVRAM`、`UEFI Shell`；
- [ ] USB 键盘可选择菜单；
- [ ] 内置键盘也能操作菜单或 OpenShell（若暂不通过，先记录，不阻塞进入 Recovery）。

首次进入 Picker 后执行一次 `Reset NVRAM`，再重新选择 Recovery。

### Gate 2：内核与 Recovery 界面

- [ ] 选择 Recovery 后进入 verbose 输出，没有早期 panic；
- [ ] 能走到 Apple 进度/图形界面，最终进入 Recovery（语言选择/恢复实用工具）；
- [ ] 终端和磁盘工具可以打开；
- [ ] U 盘在启动过程中不掉盘，日志无 xHCI/根设备错误。

### Gate 3：输入设备

- [ ] USB 鼠标可移动、点击；
- [ ] USB 键盘可输入；
- [ ] 拔掉 USB 鼠标后，内置触摸板可移动、点击、滚动；
- [ ] 内置键盘可输入；
- [ ] 只用内置键盘和触摸板可以打开终端并执行 `ioreg -l | head` 或 `diskutil list`。

### Gate 4：安装预备（非进入 Recovery 的必要条件）

- [ ] Recovery 中 `ping`/`curl` 可通，说明 RTL8168 有线网卡工作；
- [ ] `diskutil list` 能看到内置 NVMe（此时**不要**擦除）；
- [ ] 记录是否需要端口映射、是否需要额外 xHCI 补丁。

四个 Gate 都通过后，记录当前提交并打标签 `recovery-v0.1`。

## 3. 日志收集

- `-v keepsyms=1 debug=0x100` 保留屏幕输出；
- OpenCore 的 `Target=67` 会把日志写入 U 盘 EFI 分区根目录（`opencore-*.txt`）；
- `SysReport=true` 会把 ACPI/系统报告写入 EFI 分区，仅用于本地排查；
- 用手机拍照记录卡住的位置和最后几行；
- **日志可能包含 SMBIOS、路径等信息，不要提交到仓库。**

## 4. 常见现象与处理顺序

| 现象 | 优先检查 |
| --- | --- |
| Picker 不出现/看不到 U 盘 | U 盘 FAT32、`/EFI/BOOT/BOOTx64.efi` 路径、BIOS USB 启动、Secure Boot |
| 选择 Recovery 后立刻重启 | verbose 最后一行；AMD 补丁是否匹配实际 macOS 版本；SMBIOS 是否已生成 |
| 卡在 PCI/内存映射附近 | Booter quirks；不要直接套用其它机型的 MMIO 白名单 |
| 内核 panic 提到 `AppleIntelMCEReporter` | 确认 `AppleMCEReporterDisabler.kext` 已加载且顺序正确 |
| 黑屏但键盘有反应 | 先确认没有加载 GPU 驱动；检查 `UEFI → Output` 与固件 GOP；尝试外接显示或强制分辨率 |
| Picker 中键盘无反应 | USB 键盘换原生 USB-A 口；检查 `KeySupport`/`Ps2KeyboardDxe`；不要同时加载 `OpenUsbKbDxe` |
| Recovery 中触摸板不出现 | 检查 XOSI 补丁和活动 TPD 状态；对照移除 `-vi2c-force-polling`；再查 GPIO |
| U 盘中途掉盘 | 换 USB-A 口/去掉 Hub；再评估 xHCI 补丁和 USB 端口映射 |
| 有线网卡不工作 | 确认 RTL8168 驱动加载；用 `ifconfig`/`ioreg` 查看；本阶段不处理 MT7921 |

## 5. 回退

- 保留上一版 `build/EFI` 或可用 U 盘，不要覆盖唯一可启动介质；
- 失败后优先恢复上一版 EFI，再改配置；
- 不修改内置盘 ESP，直到 USB Recovery 和输入设备稳定。
