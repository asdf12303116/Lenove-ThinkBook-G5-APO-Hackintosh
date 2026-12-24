# Changelog

## [Unreleased] - Recovery 基线（静态构建完成，待实机验证）

- 导入脱敏硬件摘要与 28 张原始 DSDT/SSDT 反编译结果；
- 添加 `SSDT-CPUR`、`SSDT-USBX`、`SSDT-XOSI` 源文件；
- 添加 OpenCore 1.0.8 配置模板：AMD 26.x 内核补丁、MacBookPro16,1 SMBIOS 占位、Recovery 调试参数；
- 添加基础输入栈：PS/2 键盘、VoodooI2C + VoodooI2CHID 触摸板、VoodooPS2 键盘；
- 按 Recovery 最小集保留基础输入和有线网卡，不启用 NVMeFix、RestrictEvents 等非引导必需项；SIP 保持默认；
- 添加依赖锁文件、构建/校验/生成 SMBIOS 脚本和文档；
- 添加 Ventoy A 模式：`ExFatDxe.efi` + espack 生成默认 GPT/FAT16（额外 128 MiB）`OpenCore-EFI.img`，`--fat32` 生成 GPT/FAT32 备用镜像，Recovery 可放在 Ventoy exFAT 数据分区；
- 启用 OpenCanopy 图形化 Picker（主题 `Acidanthera\Chardonnay`）；支持 `--with-recovery` 生成 B 模式全量镜像；
- `ocvalidate 1.0.8` 静态校验通过；尚未实机启动。
