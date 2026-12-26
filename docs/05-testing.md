# 实机测试与排障

> 三张 SSDT 配置已完成安装并进入桌面。下方四项验收记录 Recovery 26.6.2（25G83，Darwin 25.6.0）的测试情况。安装后首次向导的输入问题重启后恢复。[实机记录](bringup-log.md) · [桌面检查](07-nullarc.md)

当前已确认从内置硬盘 EFI 独立启动。桌面 Wi-Fi 由日常 ESP 中的 AirportMtkWlan 2.4.7 提供（已同步到 daily 模板），接口 `en1` 活动；Recovery 模板单独保存在 `src/oc/config.recovery.plist`。

## 1. 准备

1. 备份目标机现有 ESP（或至少确认 Windows 启动项可恢复），准备第二个可启动 U 盘作为回退；
2. 首次生成个人 EFI。已有本轮镜像可跳过构建，沿用已有 SMBIOS 时见[更新说明](06-update.md)。

   ```bash
   git submodule update --init --recursive
   python3 tools/fetch_deps.py
   python3 tools/build_kexts.py
   IASL=/usr/local/bin/iasl python3 tools/build_efi.py
   python3 tools/personalize.py                    # daily → build/EFI（内置 ESP）
   python3 tools/personalize.py --profile recovery # Recovery → build/EFI-recovery
   IASL=/usr/local/bin/iasl ./tools/validate.sh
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
   python3 .cache/tools/macrecovery.py \
     -b Mac-E1008331FDC96864 -m 00000000000000000 -os latest download
   ```

   将 `build/EFI-recovery` 的内容复制为 U 盘根目录的 `EFI`，不要复制 `build/` 目录本身。恢复后的内置 ESP 使用 `build/EFI`（daily profile）。

   **或者使用 Ventoy A 模式**（详见 [08-ventoy.md](08-ventoy.md)）：

   ```bash
   python3 tools/personalize.py --profile recovery
   python3 tools/make_ventoy_img.py
   ```

   生成 `build/OpenCore-EFI.img`（GPT + FAT16，额外 128 MiB）。把镜像和 `build/recovery/com.apple.recovery.boot` 复制到 Ventoy exFAT 数据分区根目录，从 Ventoy 主菜单选择该镜像。该模式通过 `ExFatDxe.efi` 读取 exFAT 上的 Recovery，需要关闭 Secure Boot。

4. BIOS：关闭 Secure Boot、Fast Boot；UMA Frame Buffer Size 保持默认 4 GB；从原生 USB-A 口启动。

## 2. 验收门槛

### Gate 1：OpenCore Picker

- [ ] 固件启动菜单能看到 U 盘；
- [ ] 出现 OpenCore Picker，能看到 Recovery 条目、`Reset NVRAM`、`UEFI Shell`；
- [ ] USB 键盘可选择菜单；
- [ ] 内置键盘也能操作菜单或 OpenShell（若暂不通过，先记录，不阻塞进入 Recovery）。

首次进入 Picker 后执行一次 `Reset NVRAM`，再重新选择 Recovery。

### Gate 2：内核与 Recovery 界面

- [ ] 选择 Recovery 后进入 verbose 输出，记录 ACPI 诊断、16 个逻辑 CPU 枚举情况及有无早期 panic；
- [x] 已进入 Recovery 安装阶段；
- [ ] U 盘在启动过程中不掉盘，日志无 xHCI/根设备错误。

若未进入图形界面，记录最后可见输出、等待时长、黑屏或重启情况。

### Gate 3：进入图形界面后的输入设备

- [ ] 终端和磁盘工具可以打开；
- [ ] USB 鼠标可移动、点击；
- [x] 键盘可工作（本次记录未区分接口类型）；
- [x] 触摸板可工作；
- [ ] 只用内置键盘和触摸板可以打开终端并执行 `ioreg -l | head` 或 `diskutil list`。

### Gate 4：安装预备（非进入 Recovery 的必要条件）

- [x] 有线网络可工作；
- [ ] `diskutil list` 能看到内置 NVMe（此时**不要**擦除）；
- [ ] 记录是否需要端口映射；只有出现 USB 掉盘、根镜像读取错误或 xHCI 超时证据时再评估额外 xHCI 处理。

四个 Gate 都通过后，记录当前提交并打标签 `recovery-v0.1`。

## 3. 日志收集

- daily 配置已关闭 `-v keepsyms=1 debug=0x100`、`Target=67`、`AppleDebug=true` 与 `SysReport=true`；需要临时屏幕输出时，在 Picker 中选择 macOS 条目前点按或按住 `Cmd+V`（`PollAppleHotKeys=true`），或临时恢复上述 boot-args / 调试开关；
- 排查启动故障优先使用调试 U 盘 EFI；OpenCore `Target=67` 会把日志写入 EFI 分区根目录（`opencore-*.txt`），`SysReport=true` 会把 ACPI/系统报告写入 EFI 分区，均仅用于本地排查；
- OpenCore 1.0.8 RELEASE 不输出自身 `OC:` 调试日志；需要逐驱动阶段耗时请使用 DEBUG 版 OpenCore（仅调试 U 盘）；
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
| Recovery 中触摸板不出现 | 检查 I2CA、XOSI 和活动 TPD 的状态。已枚举却无输入时再排查 GPIO 与轮询 |
| U 盘中途掉盘 | 换 USB-A 口/去掉 Hub；再评估 xHCI 补丁和 USB 端口映射 |
| 有线网卡不工作 | 确认 RTL8168 驱动加载；用 `ifconfig`/`ioreg` 查看；本阶段不处理 MT7921 |

## 5. 回退

- 保留上一版 `build/EFI` 或可用 U 盘，不要覆盖唯一可启动介质；
- 失败后优先恢复上一版 EFI，再改配置；
- 不修改内置盘 ESP，直到 USB Recovery 和输入设备稳定。
