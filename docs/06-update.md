# 更新与维护

## 升级上游版本

1. 修改 `versions.lock.json` 中的版本号、URL 和 SHA256；
2. 运行 `python3 tools/fetch_deps.py`，确认哈希校验通过；
3. 运行 `python3 tools/build_efi.py` 重新组装 `EFI/`；
4. 首次生成个人 EFI 用 `python3 tools/personalize.py`（daily → `build/EFI`）或 `python3 tools/personalize.py --profile recovery`（Recovery → `build/EFI-recovery`）。已有个人配置时，`--keep` 会跳过整个复制过程，无法同步模板更新。若需沿用身份，先备份旧 `build/EFI`，在本地用新模板重建个人目录，仅将旧配置 `PlatformInfo → Generic` 中的 `SystemProductName`、`SystemSerialNumber`、`MLB`、`SystemUUID`、`ROM` 写回新个人配置。勿写入仓库模板。
5. 运行 `./tools/validate.sh`，必须看到 `No issues found`；
6. 先在 U 盘测试，确认 Gate 1–4 通过后再提交并打新标签。

## 升级 OpenCore 时需要人工复核

- `Kernel → Patch` 的 AMD 补丁是否仍适用于目标 macOS/Darwin；
- `ocvalidate` 新版本是否报告新的配置项或冲突；
- `UEFI → Drivers`、`Kexts` 的路径和顺序是否变化；
- OpenCore 版本变化后 `Misc → Security` 默认值是否改变（尤其是 `SecureBootModel`、`ScanPolicy`）。

## 升级 macOS Recovery

`macrecovery` 下载的版本可能变化。当前本地 BaseSystem 元数据为 macOS 26.6.2（25G83，Darwin 25.6.0）：

1. 从下载后的 `SystemVersion.plist` 记录实际版本、build 和 Darwin 版本；
2. 检查 AMD_Vanilla 补丁的 `MaxKernel` 是否覆盖新版本；
3. 更新 `versions.lock.json` 的 `target` 字段及 README 和相关文档；
4. 先在 U 盘验证，再更新 `recovery-v0.1` 之后的标签。

## 修改原则

- 一次提交只处理一个变量（ACPI、kext、boot-arg、USB 栈分开）；
- 不把个人 SMBIOS、日志、SysReport、`build/` 提交；
- 不直接覆盖工作正常的 EFI，保留上一版和回退 U 盘；
- 任何“参考仓库能用”的补丁，都要能对应到本机 DSDT 或本机日志。
