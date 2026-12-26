# ~/gpu — NullArc 实际部署管理目录

本目录是目标机上 NullArc 系统侧部署的唯一运行入口。ESP / OpenCore EFI 不在本目录管理范围内。

- 源码、构建、依赖与版本锁定都在项目仓库；先完成完整构建，再运行：
  ```bash
  python3 tools/deploy.py stage
  ```
  该命令从项目 `build/` 生成以下内容：
  - `payload/`：准备部署的 `NVMTLDriver.bundle`、`PhxAccel.kext`、runtime、startup、config；
  - `deploy/deploy.py`：当前部署管理器副本；
  - `tools/nullarc/`：从项目子模块安装的最新版 `nullarc-ctl` 及其所需模板。

## 目录

| 路径 | 内容 |
| --- | --- |
| `payload/` | 最近一次 `stage` 生成的待部署快照；`manifest.json` 记录全部 hash、权限、目标和来源提交 |
| `deploy/deploy.py` | 统一部署入口 |
| `tools/nullarc/` | 最新版 `nullarc-ctl`、`nullarc_ctl/`、`security/gen-cdhash-manifest.py`、`src/nmtrust/` |
| `backups/` | 每次 `apply` 前的备份和回滚清单 |
| `state/` | `staged.json` 等最近一次暂存状态 |
| `logs/` | 部署日志 |

## 常用命令

```text
~/gpu/deploy/deploy.py status
sudo ~/gpu/deploy/deploy.py check [all|runtime|startup|config|phxaccel|nvmtl]
sudo ~/gpu/deploy/deploy.py apply [all|component...] --apply
sudo ~/gpu/deploy/deploy.py rollback ~/gpu/backups/deploy-<时间> --apply
sudo ~/gpu/deploy/deploy.py m2 trial
sudo ~/gpu/deploy/deploy.py m2 accept
sudo ~/gpu/deploy/deploy.py m2 restore ~/gpu/backups/deploy-<时间>
```

`check` 是只读 dry-run；`apply`/`rollback` 需要 root 且必须显式传入 `--apply`。`apply` 在修改前完成整个选中组件的预检，失败时按备份清单逆向回滚。

`phx-vcnstage` 是本地无签名工具，比较时忽略 Mach-O `LC_UUID`，已验证 live 与 build 只有 16 字节 UUID 差异。`nvmtl` 组件使用最新版 `nullarc-ctl swap --allow-unlisted-cdhash` 和 `trust-sync --extra-binary <VCN 插件>`，保留 9 个唯一 CDHash，不运行官方 v0.14 全量 `setup`/`install` 安装器。

`check` 同时核对 bundle 内非主程序文件、`PhxAccel` 的 AuxKC UUID/路径，以及 `NMTrustList.kext` 中的 NVMTL 与 VCN 插件 CDHash。`build/firmware/copyright.txt` 仅保留在构建目录，不进入 payload，也不作为 startup 检查项。
