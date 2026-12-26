#!/usr/bin/env python3
"""Offline tests for the read-only SMCPhxSensor curses TUI (tools/sensors_tui.py)."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import sensors_tui as tui


SAMPLE_OUTPUT = "\n".join([
    "debug.phx_smc_temp_mc: 50625",
    "debug.phx_smc_pkg_mw: 7458",
    "debug.phx_smc_gpu_temp_mc: 47370",
    "debug.phx_smc_gpu_mw: 1711",
    "debug.phx_smc_fan_count: 2",
    "debug.phx_smc_fan0_rpm: 3327",
    "debug.phx_smc_fan1_rpm: 2652",
    "debug.phx_smc_fan0_count: 648",
    "debug.phx_smc_fan1_count: 813",
    "debug.phx_smc_fan_source: 2",
    "debug.phx_smc_ite_chip_id: 21873",
    "debug.phx_smc_fan_samples: 116",
    "debug.phx_smc_fan_errors: 0",
    "debug.phx_smc_samples: 464",
    "debug.phx_smc_errors: 0",
]) + "\n"


class SensorsTuiTests(unittest.TestCase):
    def test_parse_and_snapshot(self) -> None:
        values = tui.parse_sysctl_output(SAMPLE_OUTPUT + "vm.loadavg: { 1 2 3 }\n")
        self.assertNotIn("vm.loadavg", values)
        snap = tui.snapshot_from_values(values, timestamp="23:29:00")
        self.assertEqual(snap.timestamp, "23:29:00")
        self.assertEqual(snap.temp_mc, 50625)
        self.assertEqual(snap.pkg_mw, 7458)
        self.assertEqual(snap.gpu_temp_mc, 47370)
        self.assertEqual(snap.gpu_mw, 1711)
        self.assertEqual(snap.fan_count, 2)
        self.assertEqual(snap.fan0_rpm, 3327)
        self.assertEqual(snap.fan1_rpm, 2652)
        self.assertEqual(snap.fan0_count, 648)
        self.assertEqual(snap.fan1_count, 813)
        self.assertEqual(snap.fan_source, 2)
        self.assertEqual(snap.ite_chip_id, 0x5571)
        self.assertEqual(snap.fan_samples, 116)
        self.assertEqual(snap.fan_errors, 0)
        self.assertEqual(snap.smc_samples, 464)
        self.assertEqual(snap.smc_errors, 0)

    def test_read_snapshot_uses_sysctl_only(self) -> None:
        seen = {}

        def fake_runner(cmd, **kwargs):
            seen["cmd"] = cmd
            return subprocess.CompletedProcess(cmd, 0, SAMPLE_OUTPUT, "")

        snap = tui.read_snapshot(runner=fake_runner)
        self.assertEqual(seen["cmd"][0], tui.SYSCTL)
        self.assertEqual(set(seen["cmd"][1:]), set(tui.SYSCTL_KEYS))
        self.assertEqual(snap.fan0_rpm, 3327)

    def test_read_snapshot_fails_closed(self) -> None:
        def broken_runner(cmd, **kwargs):
            raise OSError("no sysctl")

        snap = tui.read_snapshot(runner=broken_runner)
        self.assertIsNone(snap.temp_mc)
        self.assertIsNone(snap.fan0_rpm)
        self.assertIsNone(snap.fan_source)

    def test_render_frame_values_and_bars(self) -> None:
        snap = tui.snapshot_from_values(tui.parse_sysctl_output(SAMPLE_OUTPUT),
                                        timestamp="23:29:00")
        history = tui.SampleHistory(16)
        history.add(snap)
        frame = "\n".join(tui.render_frame(snap, history, width=100, loadavg=(1.0, 2.0, 3.0),
                                           elapsed=65.0))
        for token in (
            "Phx Sensors  23:29:00",
            "load 1.00 2.00 3.00",
            "elapsed 01:05",
            "50.6 °C",
            "47.4 °C",
            "7.46 W",
            "1.71 W",
            "3327 RPM",
            "2652 RPM",
            "count   648",
            "count   813",
            "FNum 2",
            "backend ITE IT5571",
            "chip 0x5571",
            "fan errors 0",
            "SMC errors 0",
            "█",
            "q quit",
        ):
            self.assertIn(token, frame)
        self.assertNotIn("\n", frame.splitlines()[0])

    def test_render_frame_unavailable_is_fail_closed(self) -> None:
        snap = tui.snapshot_from_values({}, timestamp="23:29:00")
        history = tui.SampleHistory(16)
        frame = "\n".join(tui.render_frame(snap, history, width=80))
        self.assertIn("--", frame)
        self.assertIn("FNum --", frame)
        self.assertIn("backend unknown", frame)
        self.assertIn("fan errors --", frame)
        self.assertNotIn("Traceback", frame)

    def test_ascii_mode_and_sparkline(self) -> None:
        ascii_bar = tui.bar(500, 1000, 10, ascii_mode=True)
        self.assertEqual(ascii_bar, "#####-----")
        self.assertEqual(tui.bar(None, 1000, 6, ascii_mode=True), "------")
        self.assertEqual(len(tui.sparkline([0, 10, 20, 30], 3, ascii_mode=True)), 3)
        self.assertEqual(tui.sparkline([0, 10, 20], 3, ascii_mode=False), "▁▅█")
        self.assertEqual(tui.sparkline([], 3), "")

    def test_history_peaks_and_reset(self) -> None:
        history = tui.SampleHistory(8)
        s1 = tui.snapshot_from_values({"debug.phx_smc_temp_mc": "50000",
                                       "debug.phx_smc_fan0_rpm": "3000",
                                       "debug.phx_smc_fan1_rpm": "-1"})
        s2 = tui.snapshot_from_values({"debug.phx_smc_temp_mc": "60000",
                                       "debug.phx_smc_fan0_rpm": "2000",
                                       "debug.phx_smc_fan1_rpm": "1500"})
        history.add(s1)
        history.add(s2)
        self.assertEqual(history.peaks["cpu_temp"], 60000)
        self.assertEqual(history.peaks["fan0"], 3000)
        self.assertEqual(history.peaks["fan1"], 1500)
        self.assertEqual(list(history.series["cpu_temp"]), [50000, 60000])
        history.clear()
        self.assertEqual(list(history.series["cpu_temp"]), [])
        self.assertIsNone(history.peaks["fan0"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
