# 更新与维护

## 升级上游版本

1. 修改 `versions.lock.json` 中的版本号、URL 和 SHA256；
2. 运行 `python3 tools/fetch_deps.py`，确认哈希校验通过；
3. 运行 `IASL=iasl python3 tools/build_efi.py` 重新组装 `EFI/`；
4. 运行 `python3 tools/personalize.py` 生成新的 `build/EFI`（会生成新的 SMBIOS；需要保留旧身份时加 `--keep`）；
5. 运行 `IASL=iasl ./tools/validate.sh`，必须看到 `No issues found`；
6. 先在 U 盘测试，确认 Gate 1–4 通过后再提交并打新标签。

## 升级 OpenCore 时需要人工复核

- `Kernel → Patch` 的 AMD 补丁是否仍适用于目标 macOS/Darwin；
- `ocvalidate` 新版本是否报告新的配置项或冲突；
- `UEFI → Drivers`、`Kexts` 的路径和顺序是否变化；
- OpenCore 版本变化后 `Misc → Security` 默认值是否改变（尤其是 `SecureBootModel`、`ScanPolicy`）。

## 升级 macOS Recovery

`macrecovery` 下载的版本可能变化。若不再是 26.7.2：

1. 记录实际版本和 Darwin 版本；
2. 检查 AMD_Vanilla 补丁的 `MaxKernel` 是否覆盖新版本；
3. 更新 `versions.lock.json` 的 `target` 字段和本文档；
4. 先在 U 盘验证，再更新 `recovery-v0.1` 之后的标签。

## 修改原则

- 一次提交只处理一个变量（ACPI、kext、boot-arg、USB 栈分开）；
- 不把个人 SMBIOS、日志、SysReport、`build/` 提交；
- 不直接覆盖工作正常的 EFI，保留上一版和回退 U 盘；
- 任何“参考仓库能用”的补丁，都要能对应到本机 DSDT 或本机日志。
