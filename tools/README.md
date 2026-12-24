# 本地工具与构建脚本

仓库中的 Python 和 shell 文件是可审查、可提交的构建脚本。临时下载或从依赖包解出的可执行文件统一放在被 Git 忽略的 .cache/tools/，不会复制系统自带命令。

## 缓存结构

- .cache/deps/ 保存 versions.lock.json 中列出的上游压缩包、校验标记和解压目录。运行 python3 tools/fetch_deps.py 会下载并校验这些依赖。
- .cache/tools/ 保存本机临时下载的辅助工具。SOURCES.md 记录每个文件的来源和用途。
- build/ 保存 EFI、Recovery 下载目录和 Ventoy 镜像等生成物，默认不进 Git。

当前工具包括 iasl、acpiexec、ocvalidate.linux、macserial.linux、macrecovery.py、espack64。ocvalidate、macserial、macrecovery 和 espack 的权威来源是 .cache/deps/ 中由 versions.lock.json 校验的 OpenCore 或 espack 包，.cache/tools/ 中是这些文件的工作副本。iasl 和 acpiexec 不在当前锁文件中，来源和用途见 .cache/tools/SOURCES.md。`tools/build_acpi.py` 会优先自动使用 `.cache/tools/iasl`，其次使用 PATH 中的 `iasl`，也可通过 `IASL=/path/to/iasl` 指定。

## 恢复工具

新克隆先运行 python3 tools/fetch_deps.py。OpenCore 工具可以从 .cache/deps/opencore/Utilities/ 复制到 .cache/tools/，espack64 可以从 .cache/deps/espack/espack-1.2/tool/ 复制。iasl 和 acpiexec 需要从临时下载包重新取得，来源和文件用途见 .cache/tools/SOURCES.md。

Recovery 文件使用 python3 .cache/tools/macrecovery.py 下载到 build/recovery/，Ventoy 镜像只包含 build/EFI，不把 Recovery 打进 IMG。
