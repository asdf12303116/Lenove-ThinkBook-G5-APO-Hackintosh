# 更新与维护

## 升级上游版本

1. 修改 `versions.lock.json` 中的版本号、URL 和 SHA256；升级 nullarc 时先在其子模块切换到自己的 `fix/display-hidpi-backlight-wake` 分支新提交并推送，再在父仓库更新 `src/kexts/nullarc` 的 gitlink；
2. 运行 `python3 tools/fetch_deps.py`，确认哈希校验通过；
3. 重新运行 `git submodule update --init --recursive`，然后运行 `python3 tools/build_kexts.py --with-phxaccel --with-nvmtl` 重编本地 kext、`PhxAccel.kext`、`NVMTLDriver.bundle` 与工具到 `build/kexts`、`build/nvmtl`、`build/bin`；
4. 运行 `IASL=/usr/local/bin/iasl python3 tools/build_efi.py` 重新组装 `build/EFI`（从 `templates/EFI` 骨架 + 依赖 + 本地 kext + `src/` 生成）；
5. 首次生成个人 EFI 用 `python3 tools/personalize.py`（daily → `build/EFI`）或 `python3 tools/personalize.py --profile recovery`（Recovery → `build/EFI-recovery`）。`--keep` 会保留已有个人配置并跳过重建；若需沿用身份，先备份旧 `build/EFI`，重新组装后再把旧配置 `PlatformInfo → Generic` 中的 `SystemProductName`、`SystemSerialNumber`、`MLB`、`SystemUUID`、`ROM` 写回个人配置。勿写入 `src/oc/`、`templates/EFI` 或文档。
6. 系统侧部署先运行 `python3 tools/deploy.py stage`，把 `build/` 与 `src/deploy/` 准备到 `~/gpu/payload`、`~/gpu/deploy/deploy.py` 和最新版 `~/gpu/tools/nullarc/`；实际 `apply`/`rollback` 见[部署目录](09-deployment.md)。ESP/EFI 不在此部署工具内。
7. 运行 `IASL=/usr/local/bin/iasl ./tools/validate.sh`，必须看到 `No issues found` 和“全部静态校验通过”；
8. 先在 U 盘测试，确认 Gate 1–4 通过后再提交并打新标签。

## 模板、源码与依赖边界

- `src/acpi`、`src/oc`、`src/kexts`、`src/tools`、`src/startup`、`src/deploy`：可编辑源、部署配置模板与本地输入。
- `templates/EFI`：脱敏静态模板骨架；不保存 `config.plist`、`OC/ACPI/*.aml` 或 kext。
- `.cache/deps`：由 `versions.lock.json` 校验的依赖，包括 OpenCore、上游 kext、MacKernelSDK、Lilu/VirtualSMC DEBUG SDK、AMD 固件、`vulkan_headers` 与 `nullarc_release_v0130`。
- `src/kexts/nullarc`：nullarc 子模块（自己的 fork 分支）；不要复制其源码到父仓库其他目录。
- `build/`：全部生成物，禁止提交。
- `~/gpu`：实际部署管理目录（`deploy/deploy.py`、`payload/`、最新 `tools/nullarc/`、`backups/`、`state/`）；ESP/EFI 不在其管理范围。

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
