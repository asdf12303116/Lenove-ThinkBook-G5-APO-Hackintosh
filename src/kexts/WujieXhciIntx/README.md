# WujieXhciIntx

AMD Phoenix xHCI INTx interrupt workaround. Upstream: https://github.com/QiRanChenk/MECHREVO-WUJIE15XA-8745HS-Hackintosh (`src/WujieXhciIntx/`), commit `1ad2513d9c6e876b68393867e61caa4246232c00`, MIT.

Rebuild from the repository root (outputs to `build/kexts/WujieXhciIntx.kext`):

```sh
python3 tools/fetch_deps.py
python3 tools/build_kexts.py
```

Enable with boot-arg `wujiexhci=1` (switches to INTx 45 s after load; `wujiexhci=N` uses N seconds for N > 1). Runtime controls: `sysctl debug.wujiexhci`, `debug.wujiexhci_irqs`, `debug.wujiexhci_spurious`, `debug.wujiexhci_storms`.
