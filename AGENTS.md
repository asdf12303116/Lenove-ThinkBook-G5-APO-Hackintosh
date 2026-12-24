# Repository Guidelines

## Project Structure & Module Organization

This repository builds an OpenCore USB/Recovery environment for the Lenovo ThinkBook 16 G5+ APO. Keep source and generated files distinct:

- `src/acpi/` contains editable SSDT DSL sources.
- `src/oc/config.plist` is the sanitized OpenCore configuration template.
- `EFI/` is the tracked, sanitized EFI template assembled from the sources.
- `hwinfo/` stores sanitized hardware summaries and original ACPI disassemblies.
- `tools/` contains dependency fetching, ACPI/EFI builds, personalization, Ventoy image creation, and validation scripts.
- `docs/` records hardware decisions, bring-up tests, updates, and troubleshooting.
- `LICENSES/` and `THIRD_PARTY_NOTICES.md` document bundled upstream components.

Generated `build/` and `.cache/` content is local-only.

## Build, Test, and Development Commands

Install Python 3, `unzip`, and `iasl` (`acpica-tools` on Debian/Ubuntu). Run the normal workflow from the repository root:

```bash
python3 tools/fetch_deps.py
IASL=iasl python3 tools/build_efi.py
python3 tools/personalize.py
IASL=iasl ./tools/validate.sh
```

These commands fetch locked dependencies, compile ACPI and assemble `EFI/`, create a machine-specific `build/EFI`, then run ACPI, OpenCore, reference, and template privacy checks. Use `python3 tools/make_ventoy_img.py` when creating the Ventoy image.

## Coding Style & Naming Conventions

Use readable Python with four-space indentation, type hints where practical, and standard library modules before adding dependencies. Keep shell scripts POSIX-friendly where possible and retain `set -euo pipefail` in Bash scripts. Name ACPI sources and generated AML files with descriptive uppercase SSDT names, such as `SSDT-XOSI.dsl`. Preserve OpenCore plist key structure and ordering when editing configuration.

## Testing Guidelines

Run `IASL=iasl ./tools/validate.sh` after changes to ACPI, kext references, drivers, or `config.plist`. For hardware changes, follow the four recovery gates in `docs/05-testing.md` and record results in `docs/bringup-log.md`. Static validation does not replace real-device testing.

## Commit & Pull Request Guidelines

Use the established Conventional Commit style with a focused scope, for example `fix(boot): adjust MMIO whitelist` or `docs: update recovery steps`. Keep each commit focused on one variable or subsystem. Pull requests should describe the hardware or boot behavior changed, list validation commands and real-device results, link relevant documentation, and include photos or logs only after removing SMBIOS, UUID, MAC, and other machine identifiers.

## Security & Configuration Tips

Never commit `build/`, personal SMBIOS values, OpenCore logs, SysReports, or raw hardware exports. Keep the sanitized root `EFI/` template free of machine identifiers. Test new EFI builds from USB and retain a known-good fallback before changing the internal disk ESP.
