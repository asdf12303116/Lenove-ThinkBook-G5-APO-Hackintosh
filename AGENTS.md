# Repository Guidelines

## Project Structure & Module Organization

This repository builds an OpenCore USB/Recovery environment for the Lenovo ThinkBook 16 G5+ APO. Keep source, templates, dependencies, and generated files distinct:

- `src/acpi/` contains editable SSDT DSL sources.
- `src/oc/config.plist` and `src/oc/config.recovery.plist` are sanitized OpenCore configuration sources (daily and Recovery).
- `src/kexts/` contains local kext source and submodule only: `WujieXhciIntx/` and the `nullarc/` git submodule on our maintained branch. Upstream kexts (including `AirportMtkWlan` and codeless `AppleMCEReporterDisabler`) are fetched from `versions.lock.json` into `.cache/deps/`.
- `src/tools/phx-vcnstage/` contains the local selector-125 staging tool source; `src/startup/` contains startup configs and the local `phx_v2_startup.py` patch.
- `templates/EFI/` is the tracked, sanitized static EFI skeleton (BOOT/OpenCore/Drivers/Tools/Resources). It must not contain generated `config.plist`, `OC/ACPI/*.aml`, or kexts.
- `hwinfo/` stores sanitized hardware summaries and original ACPI disassemblies.
- `tools/` contains dependency fetching, local kext building, ACPI/EFI assembly, personalization, Ventoy image creation, and validation scripts.
- `docs/` records hardware decisions, bring-up tests, updates, provenance, and troubleshooting.
- `versions.lock.json` pins upstream archives, SDKs, debug headers, and the AMD firmware package.

Generated `build/` and `.cache/` content is local-only. `build/EFI` is assembled from `templates/EFI` + dependencies + local build outputs; `build/kexts`, `build/bin`, `build/firmware`, and `build/runtime` hold local artifacts.

## Build, Test, and Development Commands

On macOS with Xcode Command Line Tools, Python 3, `unzip`, `patch`, and `iasl`:

```bash
git submodule update --init --recursive
python3 tools/fetch_deps.py
python3 tools/build_kexts.py --with-phxaccel --with-nvmtl
IASL=/usr/local/bin/iasl python3 tools/build_efi.py
python3 tools/personalize.py
python3 tools/personalize.py --profile recovery
IASL=/usr/local/bin/iasl ./tools/validate.sh
python3 tools/deploy.py stage
```

`fetch_deps.py` downloads and verifies locked dependencies into `.cache/deps/` (including `vulkan_headers` and the official `nullarc_release_v0130` tarball for the local 15bf `NVMTLDriver.bundle`). `build_kexts.py` builds the nullarc kexts, WujieXhciIntx, and userland tools into `build/kexts`/`build/bin`; with `--with-phxaccel` and `--with-nvmtl` it also builds system-side `PhxAccel.kext` into `build/kexts/` and `NVMTLDriver.bundle` into `build/nvmtl/` (requires macOS Command Line Tools, the pinned MacKernelSDK, and the Lilu/VirtualSMC DEBUG SDKs). `build_efi.py` compiles ACPI sources into `build/EFI/OC/ACPI`, copies upstream/local kexts, and stages runtime scripts and firmware. `personalize.py` injects a machine-specific SMBIOS into `build/EFI` or `build/EFI-recovery`. `tools/deploy.py stage` prepares `~/gpu/payload`, `~/gpu/deploy/deploy.py`, and the latest `nullarc-ctl` in `~/gpu/tools/nullarc/`; see `docs/09-deployment.md` for the NullArc system deployment workflow. Run `validate.sh` after ACPI, kext, driver, or config changes. Use `python3 tools/make_ventoy_img.py` when creating the Ventoy image.

## Coding Style & Naming Conventions

Use readable Python with four-space indentation, type hints where practical, and standard library modules before adding dependencies. Keep shell scripts POSIX-friendly where possible and retain `set -euo pipefail` in Bash scripts. Name ACPI sources and generated AML files with descriptive uppercase SSDT names, such as `SSDT-XOSI.dsl`. Preserve OpenCore plist key structure and ordering when editing configuration.

## Testing Guidelines

Run `IASL=iasl ./tools/validate.sh` after changes to ACPI, kext references, drivers, or `config.plist`. It validates source configs and generated builds, checks file references, source SMBIOS placeholders, and template boundaries. For hardware changes, follow the four recovery gates in `docs/05-testing.md` and record results in `docs/bringup-log.md`. Static validation does not replace real-device testing.

## Commit & Pull Request Guidelines

Use the established Conventional Commit style with a focused scope, for example `fix(boot): adjust MMIO whitelist` or `docs: update recovery steps`. Keep each commit focused on one variable or subsystem. Update `src/kexts/nullarc` only by pinning a new submodule commit from our fork branch; upstream nullarc commits are pushed to the fork branch. Pull requests should describe the hardware or boot behavior changed, list validation commands and real-device results, link relevant documentation, and include photos or logs only after removing SMBIOS, UUID, MAC, and other machine identifiers.

## Security & Configuration Tips

Never commit `build/`, personal SMBIOS values, OpenCore logs, SysReports, `bootlog/`, `hwinfo/other/`, or raw hardware exports. Keep `src/oc/`, `templates/EFI/`, and docs free of machine identifiers. Test new EFI builds from USB and retain a known-good fallback before changing the internal disk ESP.
