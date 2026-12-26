# 本地工具与构建脚本

仓库中的 Python 和 shell 文件是可审查、可提交的构建脚本。临时下载或解出的依赖、SDK 和工具放在被 Git 忽略的 `.cache/` 与 `build/`，不会复制系统自带命令。

## 目录与依赖

- `versions.lock.json` + `.cache/deps/`：上游 kext 发布包（包括 `airportmtkwlan` 与 `applemcereporterdisabler`）、OpenCore、espack、OcBinaryData、MacKernelSDK、Lilu/VirtualSMC DEBUG SDK、Debian AMD 固件包、`vulkan_headers`（NVMTLDriver 编译头文件）以及 `nullarc_release_v0130`（本地 NVMTLDriver.bundle 组装基准）。运行 `python3 tools/fetch_deps.py` 下载、校验并解压；`fetch_deps.py` 支持 zip、tar.gz、单文件和 Debian `.deb`（`type: "deb"`，从 `data.tar.*` 提取固件并按符号链接目标解出普通文件），解压 zip 时会跳过 `__MACOSX/` 与 `._*` AppleDouble 元数据。
- `.cache/tools/`：本机临时下载的辅助工具（`iasl`、`acpiexec` 等），来源和用途见 `.cache/tools/SOURCES.md`。OpenCore 工具可从 `.cache/deps/opencore/Utilities/` 复制。
- `src/kexts/nullarc/`：nullarc git submodule，固定在 `asdf12303116/nullarc` 的 `fix/display-hidpi-backlight-wake` 分支（基于 release `v0.14.0`，tip `163b9723`，包含 15bf NVMTL profile 匹配提交与 SMCPhxSensor 1.3.0 ITE IT5571 只读风扇回退）。使用前运行 `git submodule update --init --recursive`。
- `src/deploy/`：本机 NullArc 部署配置模板（LaunchDaemon plist、Preferences 配置、`nvmtl-allow.txt`）与 `~/gpu/README.md` 模板。
- `build/`：所有生成物。

## 脚本职责

| 脚本 | 作用 | 输出 |
| --- | --- | --- |
| `tools/fetch_deps.py` | 下载并校验 `versions.lock.json` 的全部依赖 | `.cache/deps/` |
| `tools/build_kexts.py` | 编译 nullarc kext（NMTrust、PhxBringup、PhxCPPC、SMCPhxSensor）、WujieXhciIntx、`phx-vcnstage`、`phx_boot_bringup`；`--with-phxaccel` / `--with-nvmtl` 额外编译 `PhxAccel.kext` / 15bf `NVMTLDriver.bundle` | `build/kexts/`、`build/bin/`、`build/obj/`、`build/nvmtl/` |
| `tools/deploy.py` | 暂存系统侧部署快照到 `~/gpu/payload`，安装最新 `nullarc-ctl` 到 `~/gpu/tools/nullarc`，统一 `status`/`check`/`apply`/`rollback`/`m2`；`check` 覆盖 bundle 附带文件、AuxKC、NMTrustList/VCN 信任链；`copyright.txt` 不部署；不管理 ESP/EFI | `~/gpu/payload/`、`~/gpu/deploy/`、`~/gpu/tools/nullarc/`、`~/gpu/backups/` |
| `tools/sensors_tui.py` | 只读终端 TUI（Python 标准库 `curses`）：显示 CPU/GPU 温度与功耗、两路 ITE IT5571 风扇 RPM/count、错误计数、负载、柱状条和 sparkline；`--once` 输出一帧，`--ascii` 使用 ASCII 字符 | 终端界面（`python3 tools/sensors_tui.py`） |
| `tools/build_acpi.py` | 用 `iasl` 编译 `src/acpi/*.dsl` | `build/EFI/OC/ACPI/*.aml` |
| `tools/build_efi.py` | 从 `templates/EFI` 骨架、依赖、本地 kext 组装；生成 Nullarc 运行时脚本、startup 配置和固件 | `build/EFI/`、`build/runtime/`、`build/firmware/` |
| `tools/personalize.py` | 在 `build/EFI` 注入唯一 SMBIOS，或生成 `build/EFI-recovery` | `build/EFI/`、`build/EFI-recovery/`、`SMBIOS*.txt` |
| `tools/make_ventoy_img.py` | 用 espack 打包 Recovery/daily EFI 为 GPT+FAT16 镜像 | `build/OpenCore-EFI.img` |
| `tools/validate.sh` | ACPI 编译、`ocvalidate`、配置引用、模板脱敏与目录边界检查 | 退出码 |

## 本地编译所需输入

- macOS Xcode Command Line Tools：`clang`、`clang++`、`codesign`、`plutil`、`nm`、`dwarfdump`、`otool` 等。
- `.cache/deps/mackernelsdk/MacKernelSDK-3f750085caa17ec3a7880f11c11bf4f48cd6a164`
- `.cache/deps/lilu_debug/Lilu.kext`（Lilu 1.7.2 DEBUG，供插件 SDK 头文件）
- `.cache/deps/virtualsmc_debug/`（VirtualSMC 1.3.8 DEBUG，供 VirtualSMCSDK 头文件）
- `/System/Library/KernelCollections/BootKernelExtensions.kc`（符号校验目标，随当前系统提供）

`build_kexts.py --with-phxaccel` 可额外编译系统侧 `PhxAccel.kext` 到 `build/kexts/`；`--with-nvmtl` 会以子模块 `src/nmplugin` 为源码、`.cache/deps/vulkan_headers` 为 Vulkan 头文件、`.cache/deps/nullarc_release_v0130` 的原始 bundle 为伴随资源，重新编译并签名 `NVMTLDriver.bundle` 到 `build/nvmtl/NVMTLDriver.bundle`，并写 `build/nvmtl/manifest.json`。两者都不进入 EFI。

## 系统侧部署 `~/gpu`

`tools/deploy.py stage` 准备 `~/gpu/payload`、`~/gpu/deploy/deploy.py`、`~/gpu/tools/nullarc/`（来自子模块的最新一代 `nullarc-ctl` 及其 `security/`、`src/nmtrust/` 依赖）。运行入口是 `~/gpu/deploy/deploy.py`，ESP/EFI 不在其范围内。`check` 只读比较，`apply --apply`/`rollback --apply` 需要 root 且带备份事务；`m2 trial`/`m2 accept` 复用 M2 验收逻辑。细节见 `docs/09-deployment.md`。

传感器实时界面（只读 `debug.phx_smc_*`，无需 root）：

```bash
python3 tools/sensors_tui.py                 # curses TUI，q 退出 / p 暂停 / r 清空历史
python3 tools/sensors_tui.py --once          # 非 TTY 输出一帧
python3 tools/sensors_tui.py --ascii         # ASCII 柱状条/sparkline
```

## 固件与运行时

- `build/firmware/`：9 个 AMD 启动固件、`vcn_4_0_2.bin` 与 Debian 包 `copyright.txt`，来源见 `versions.lock.json` 的 `amdgpu_firmware`。`copyright.txt` 仅作为构建目录许可证说明保留，`tools/deploy.py stage` 不把它放入 payload，也不纳入 `startup` 检查。
- `build/bin/`：`phx-vcnstage`（本地 `src/tools/phx-vcnstage/phx-vcnstage.cpp` 编译）与 `phx_boot_bringup`（nullarc `tools/phxctl/phx_boot_bringup.c` 编译）。
- `build/runtime/Nullarc/`：来自 nullarc 子模块的 `phx-m2-rearm.sh`、`phx-zerocopy.sh`、`phx-power-tune.sh`、`phx-vcn.sh`，以及由 `lifecycle_ops.py` 生成的 `nullarc-boot-orchestrator.sh`。
- `build/runtime/startup/`：从子模块复制并应用 `src/startup/phx_v2_startup.local.patch` 的 `phx_v2_startup.py`，以及 `src/startup/` 中的 `startup-config.m2.json`、`startup-config.trial.json`、`pm-gate.conf`。

`phx-vcnstage` 源码为本地实现（`src/tools/phx-vcnstage/`），nullarc 上游未跟踪该工具源码/二进制（上游 `tools/phxctl/vcnboot.cpp` 使用 debug selector 104/105，不是 selector 125 的等价替代）。

## Recovery 下载

Recovery 文件使用 `python3 .cache/tools/macrecovery.py` 下载到 `build/recovery/`；Ventoy 镜像默认只包含 `build/EFI-recovery`，不把 Recovery 打进 IMG。
