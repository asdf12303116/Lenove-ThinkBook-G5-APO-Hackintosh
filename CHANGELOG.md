# Changelog

## [Unreleased] - Recovery 基线（已进入图形 Picker 与 Recovery 内核，排查早期 panic）

- 导入脱敏硬件摘要与 28 张原始 DSDT/SSDT 反编译结果；
- 添加 `SSDT-CPUR`、`SSDT-USBX`、`SSDT-XOSI` 源文件；
- 添加 OpenCore 1.0.8 配置模板：AMD 26.x 内核补丁、MacBookPro16,1 SMBIOS 占位、Recovery 调试参数；
- 添加基础输入栈：PS/2 键盘、VoodooI2C + VoodooI2CHID 触摸板、VoodooPS2 键盘；
- 按 Recovery 最小集保留基础输入和有线网卡，不启用 NVMeFix；
- 按 7840 参考配置与 nullarc `Sample.plist` 加入 Recovery 阶段的 `AMFIPass.kext`、`RestrictEvents.kext`、AMFI 放行参数与 `csr-active-config=7F080000`；nullarc 阶段需改用 `NMTrust`；
- 添加依赖锁文件、构建/校验/生成 SMBIOS 脚本和文档；
- 添加 Ventoy A 模式：`ExFatDxe.efi` + espack 生成 GPT/FAT16（额外 128 MiB）`OpenCore-EFI.img`，Recovery 放在 Ventoy exFAT 数据分区；移除未采用的 FAT32 备用镜像和 B 模式全量镜像；
- 启用 OpenCanopy 图形化 Picker（主题 `Acidanthera\Chardonnay`）；
- 实机已验证默认镜像可进入图形 Picker；选择 Recovery 后曾在 AppleKeyStore 初始化阶段 panic，已按参考补齐 AMFIPass/AMFI 配置与 `Booter → MmioWhitelist` 待复测；
- `ocvalidate 1.0.8` 静态校验通过。
