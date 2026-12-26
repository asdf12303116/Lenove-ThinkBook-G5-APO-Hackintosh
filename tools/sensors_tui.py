#!/usr/bin/env python3
"""Read-only curses TUI for SMCPhxSensor CPU/GPU telemetry and ITE IT5571 fan RPM.

Data comes only from read-only `debug.phx_smc_*` sysctls; this tool never opens the
AppleSMC device and never touches EC/ITE/PWM registers.  Python standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import locale
import os
import shutil
import subprocess
import sys
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Deque, Dict, List, Optional, Sequence, Tuple

SYSCTL = "/usr/sbin/sysctl"

SYSCTL_KEYS = (
    "debug.phx_smc_temp_mc",
    "debug.phx_smc_pkg_mw",
    "debug.phx_smc_gpu_temp_mc",
    "debug.phx_smc_gpu_mw",
    "debug.phx_smc_fan_count",
    "debug.phx_smc_fan0_rpm",
    "debug.phx_smc_fan1_rpm",
    "debug.phx_smc_fan0_count",
    "debug.phx_smc_fan1_count",
    "debug.phx_smc_fan_source",
    "debug.phx_smc_ite_chip_id",
    "debug.phx_smc_fan_samples",
    "debug.phx_smc_fan_errors",
    "debug.phx_smc_samples",
    "debug.phx_smc_errors",
)

FAN_SOURCE_NAMES = {
    0: "none",
    1: "ACPI GZFD.WMAE",
    2: "ITE IT5571",
}

FAN_RPM_BAR_MAX = 5000.0
CPU_POWER_BAR_MAX_MW = 60000.0
GPU_POWER_BAR_MAX_MW = 60000.0
TEMP_BAR_MAX_MC = 100000.0

ASCII_BLOCKS = "_.-"
UNICODE_BLOCKS = "▁▂▃▄▅▆▇█"


@dataclass
class SensorSnapshot:
    timestamp: str = ""
    temp_mc: Optional[int] = None
    pkg_mw: Optional[int] = None
    gpu_temp_mc: Optional[int] = None
    gpu_mw: Optional[int] = None
    fan_count: Optional[int] = None
    fan0_rpm: Optional[int] = None
    fan1_rpm: Optional[int] = None
    fan0_count: Optional[int] = None
    fan1_count: Optional[int] = None
    fan_source: Optional[int] = None
    ite_chip_id: Optional[int] = None
    fan_samples: Optional[int] = None
    fan_errors: Optional[int] = None
    smc_samples: Optional[int] = None
    smc_errors: Optional[int] = None


def parse_sysctl_output(text: str) -> Dict[str, str]:
    values: Dict[str, str] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key.startswith("debug.phx_smc_"):
            values[key] = value.strip()
    return values


def _int_value(values: Dict[str, str], key: str) -> Optional[int]:
    raw = values.get(key)
    if raw is None:
        return None
    try:
        return int(raw.split()[0])
    except (ValueError, IndexError):
        return None


def snapshot_from_values(values: Dict[str, str], timestamp: Optional[str] = None) -> SensorSnapshot:
    return SensorSnapshot(
        timestamp=timestamp or datetime.datetime.now().strftime("%H:%M:%S"),
        temp_mc=_int_value(values, "debug.phx_smc_temp_mc"),
        pkg_mw=_int_value(values, "debug.phx_smc_pkg_mw"),
        gpu_temp_mc=_int_value(values, "debug.phx_smc_gpu_temp_mc"),
        gpu_mw=_int_value(values, "debug.phx_smc_gpu_mw"),
        fan_count=_int_value(values, "debug.phx_smc_fan_count"),
        fan0_rpm=_int_value(values, "debug.phx_smc_fan0_rpm"),
        fan1_rpm=_int_value(values, "debug.phx_smc_fan1_rpm"),
        fan0_count=_int_value(values, "debug.phx_smc_fan0_count"),
        fan1_count=_int_value(values, "debug.phx_smc_fan1_count"),
        fan_source=_int_value(values, "debug.phx_smc_fan_source"),
        ite_chip_id=_int_value(values, "debug.phx_smc_ite_chip_id"),
        fan_samples=_int_value(values, "debug.phx_smc_fan_samples"),
        fan_errors=_int_value(values, "debug.phx_smc_fan_errors"),
        smc_samples=_int_value(values, "debug.phx_smc_samples"),
        smc_errors=_int_value(values, "debug.phx_smc_errors"),
    )


def read_snapshot(sysctl_bin: str = SYSCTL,
                  runner: Callable[..., subprocess.CompletedProcess] = subprocess.run
                  ) -> SensorSnapshot:
    try:
        proc = runner([sysctl_bin, *SYSCTL_KEYS], capture_output=True, text=True, timeout=3)
        return snapshot_from_values(parse_sysctl_output(proc.stdout or ""))
    except Exception:
        # Keep the UI alive (showing --) if sysctl or the sensor kext is temporarily missing.
        return snapshot_from_values({})


def read_loadavg() -> Optional[Tuple[float, float, float]]:
    try:
        a, b, c = os.getloadavg()
        return a, b, c
    except OSError:
        return None


class SampleHistory:
    names = ("cpu_temp", "cpu_power", "gpu_temp", "gpu_power", "fan0", "fan1")

    def __init__(self, maxlen: int = 120) -> None:
        self.maxlen = max(8, maxlen)
        self.series: Dict[str, Deque[Optional[int]]] = {
            name: deque(maxlen=self.maxlen) for name in self.names
        }
        self.peaks: Dict[str, Optional[int]] = {name: None for name in self.names}

    def add(self, snapshot: SensorSnapshot) -> None:
        values = {
            "cpu_temp": snapshot.temp_mc,
            "cpu_power": snapshot.pkg_mw,
            "gpu_temp": snapshot.gpu_temp_mc,
            "gpu_power": snapshot.gpu_mw,
            "fan0": snapshot.fan0_rpm,
            "fan1": snapshot.fan1_rpm,
        }
        for name, value in values.items():
            self.series[name].append(value)
            if value is not None and value >= 0:
                old = self.peaks[name]
                if old is None or value > old:
                    self.peaks[name] = value

    def clear(self) -> None:
        for dq in self.series.values():
            dq.clear()
        for name in self.peaks:
            self.peaks[name] = None


def _fmt_temp(mc: Optional[int]) -> str:
    if mc is None or mc < 0:
        return "--"
    return f"{mc / 1000.0:.1f} °C"


def _fmt_power(mw: Optional[int]) -> str:
    if mw is None or mw < 0:
        return "--"
    return f"{mw / 1000.0:.2f} W"


def _fmt_rpm(rpm: Optional[int]) -> str:
    if rpm is None or rpm < 0:
        return "--"
    return f"{rpm} RPM"


def _fmt_count(count: Optional[int]) -> str:
    if count is None or count < 0:
        return "--"
    return str(count)


def _fmt_chip(chip: Optional[int]) -> str:
    if chip is None or chip == 0:
        return "--"
    return f"0x{chip:04X}"


def _fmt_source(source: Optional[int]) -> str:
    if source is None:
        return "unknown"
    return FAN_SOURCE_NAMES.get(source, f"source {source}")


def bar(value: Optional[int], maxval: float, width: int, ascii_mode: bool = False) -> str:
    width = max(1, width)
    fill = "#" if ascii_mode else "█"
    empty = "-" if ascii_mode else "░"
    if value is None or value < 0 or maxval <= 0:
        return empty * width
    frac = max(0.0, min(1.0, float(value) / maxval))
    filled = int(round(frac * width))
    return fill * filled + empty * (width - filled)


def sparkline(values: Sequence[Optional[int]], width: int, ascii_mode: bool = False) -> str:
    blocks = ASCII_BLOCKS if ascii_mode else UNICODE_BLOCKS
    points = [v for v in values if v is not None and v >= 0]
    if not points or width <= 0:
        return ""
    points = points[-width:]
    lo = min(points)
    hi = max(points)
    span = hi - lo
    if span <= 0:
        span = 1
    out: List[str] = []
    for value in points:
        idx = int(round((value - lo) / span * (len(blocks) - 1)))
        idx = max(0, min(len(blocks) - 1, idx))
        out.append(blocks[idx])
    return "".join(out)


def render_frame(snapshot: Optional[SensorSnapshot], history: SampleHistory,
                 width: int = 100, loadavg: Optional[Tuple[float, float, float]] = None,
                 elapsed: float = 0.0, paused: bool = False,
                 ascii_mode: bool = False) -> List[str]:
    width = max(60, width)
    bar_width = max(12, min(28, width - 66))
    spark_width = max(12, min(48, width - 28))
    lines: List[str] = []

    if snapshot is None:
        lines.append("Phx Sensors  waiting for sysctl debug.phx_smc_* ...")
        lines.append("q quit  p pause  r reset")
        return lines

    load = "--"
    if loadavg is not None:
        load = f"{loadavg[0]:.2f} {loadavg[1]:.2f} {loadavg[2]:.2f}"
    mins, secs = divmod(int(elapsed), 60)
    status = "  PAUSED" if paused else ""
    lines.append(f"Phx Sensors  {snapshot.timestamp}  load {load}  elapsed {mins:02d}:{secs:02d}{status}")
    lines.append("-" * min(width, 100))

    temp = snapshot.temp_mc
    pkg = snapshot.pkg_mw
    gpu_temp = snapshot.gpu_temp_mc
    gpu_power = snapshot.gpu_mw
    lines.append(
        f"CPU  {_fmt_temp(temp):>8}  {_fmt_power(pkg):>8}  "
        f"{bar(pkg, CPU_POWER_BAR_MAX_MW, bar_width, ascii_mode)}  "
        f"peak {_fmt_power(history.peaks.get('cpu_power'))}"
    )
    lines.append(
        f"     {bar(temp, TEMP_BAR_MAX_MC, bar_width, ascii_mode)}  "
        f"peak {_fmt_temp(history.peaks.get('cpu_temp'))}"
    )
    lines.append(
        f"GPU  {_fmt_temp(gpu_temp):>8}  {_fmt_power(gpu_power):>8}  "
        f"{bar(gpu_power, GPU_POWER_BAR_MAX_MW, bar_width, ascii_mode)}  "
        f"peak {_fmt_power(history.peaks.get('gpu_power'))}"
    )
    lines.append(
        f"     {bar(gpu_temp, TEMP_BAR_MAX_MC, bar_width, ascii_mode)}  "
        f"peak {_fmt_temp(history.peaks.get('gpu_temp'))}"
    )
    lines.append("-" * min(width, 100))
    lines.append(
        f"FAN 0  {_fmt_rpm(snapshot.fan0_rpm):>8}  count {_fmt_count(snapshot.fan0_count):>5}  "
        f"{bar(snapshot.fan0_rpm, FAN_RPM_BAR_MAX, bar_width, ascii_mode)}"
    )
    lines.append(
        f"FAN 1  {_fmt_rpm(snapshot.fan1_rpm):>8}  count {_fmt_count(snapshot.fan1_count):>5}  "
        f"{bar(snapshot.fan1_rpm, FAN_RPM_BAR_MAX, bar_width, ascii_mode)}"
    )
    lines.append(
        f"FNum {snapshot.fan_count if snapshot.fan_count is not None else '--'}  "
        f"backend {_fmt_source(snapshot.fan_source)}  "
        f"chip {_fmt_chip(snapshot.ite_chip_id)}  "
        f"fan errors {_fmt_count(snapshot.fan_errors)}  "
        f"SMC errors {_fmt_count(snapshot.smc_errors)}"
    )
    lines.append(
        f"fan samples {_fmt_count(snapshot.fan_samples)}  "
        f"SMC samples {_fmt_count(snapshot.smc_samples)}"
    )
    lines.append("-" * min(width, 100))
    lines.append(
        "CPU temp  "
        + sparkline(list(history.series["cpu_temp"]), spark_width, ascii_mode)
    )
    lines.append(
        "CPU power "
        + sparkline(list(history.series["cpu_power"]), spark_width, ascii_mode)
    )
    lines.append(
        "GPU temp  "
        + sparkline(list(history.series["gpu_temp"]), spark_width, ascii_mode)
    )
    lines.append(
        "GPU power "
        + sparkline(list(history.series["gpu_power"]), spark_width, ascii_mode)
    )
    lines.append(
        "Fan 0 RPM "
        + sparkline(list(history.series["fan0"]), spark_width, ascii_mode)
    )
    lines.append(
        "Fan 1 RPM "
        + sparkline(list(history.series["fan1"]), spark_width, ascii_mode)
    )
    lines.append("q quit  p pause  r reset history")
    return lines


def run_curses(args: argparse.Namespace) -> int:
    try:
        import curses
    except ImportError:
        print("curses module is not available", file=sys.stderr)
        return 1

    def draw_loop(stdscr) -> None:
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        stdscr.keypad(True)
        stdscr.timeout(100)
        history = SampleHistory(args.history)
        snapshot: Optional[SensorSnapshot] = None
        start = time.monotonic()
        last_sample = 0.0
        paused = False

        while True:
            now = time.monotonic()
            if not paused and (snapshot is None or now - last_sample >= args.interval):
                snapshot = read_snapshot()
                history.add(snapshot)
                last_sample = now
            maxy, maxx = stdscr.getmaxyx()
            stdscr.erase()
            lines = render_frame(
                snapshot,
                history,
                width=maxx,
                loadavg=read_loadavg(),
                elapsed=now - start,
                paused=paused,
                ascii_mode=args.ascii,
            )
            for y, line in enumerate(lines[: max(0, maxy - 1)]):
                try:
                    stdscr.addnstr(y, 0, line, max(1, maxx - 1))
                except curses.error:
                    pass
            stdscr.refresh()
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 27):
                break
            if key in (ord("p"), ord("P")):
                paused = not paused
            if key in (ord("r"), ord("R")):
                history = SampleHistory(args.history)

    try:
        curses.wrapper(draw_loop)
    except KeyboardInterrupt:
        pass
    except curses.error as exc:
        print(f"curses 初始化失败（需要在交互式终端中运行）: {exc}", file=sys.stderr)
        return 1
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=1.0,
                        help="screen refresh seconds (default: 1.0; fan sysctls update every 2s)")
    parser.add_argument("--history", type=int, default=120,
                        help="number of samples kept for sparklines (default: 120)")
    parser.add_argument("--ascii", action="store_true", help="use ASCII bars/sparklines")
    parser.add_argument("--once", action="store_true",
                        help="print one formatted frame and exit (works without a TTY)")
    args = parser.parse_args(argv)
    if args.interval < 0.2:
        parser.error("--interval must be >= 0.2")
    if args.history < 8:
        parser.error("--history must be >= 8")

    if args.once:
        snapshot = read_snapshot()
        history = SampleHistory(args.history)
        history.add(snapshot)
        width = shutil.get_terminal_size((100, 30)).columns
        for line in render_frame(snapshot, history, width=width, loadavg=read_loadavg(),
                                 ascii_mode=args.ascii):
            print(line)
        return 0

    if not sys.stdout.isatty():
        print("sensors_tui: 需要交互式终端；非 TTY 可用 --once 输出一帧", file=sys.stderr)
        return 1

    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    return run_curses(args)


if __name__ == "__main__":
    raise SystemExit(main())
