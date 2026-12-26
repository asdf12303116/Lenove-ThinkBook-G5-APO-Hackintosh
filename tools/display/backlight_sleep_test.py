#!/usr/bin/env python3
"""Automated smoke/regression test for the PhxAccel backlight fade/sleep fixes.

Runs on the local macOS GUI session (including over SSH as the console user).
It changes the internal display brightness briefly and triggers display sleep
with pmset displaysleepnow; it does not sleep the system and does not verify
the physical wake-frame flash visually (use slow-motion video for that).

Exit code 0 = all automated checks PASS, 1 = a check failed or environment did
not match the expected af491831 build.
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

EXPECTED_DRIVER_SHA = "fa73783f24fbe096e1ad2e6b3d878c8ca0243d6f67105ca88bfe1afb3d94c5e7"
EXPECTED_DRIVER_UUID = "C8E25CE7-52A9-3B34-9CB5-D610AD5BC23B"
LIVE_DRIVER = Path("/Library/Extensions/PhxAccel.kext/Contents/MacOS/PhxAccel")
IOREG = "/usr/sbin/ioreg"
PMSET = "/usr/bin/pmset"
CAFFEINATE = "/usr/bin/caffeinate"
SYSCTL = "/usr/sbin/sysctl"

# Brightness levels chosen for the user-target smoke test (avoid 0 and max).
BRIGHTNESS_LEVELS = (640, 832)
# Delay from pmset displaysleepnow to wake. The sweep spans early cancel,
# fade-in-progress and post-off wake.
SLEEP_DELAYS = (0.08, 0.18, 0.35, 0.55, 0.8, 1.2, 2.0)


class TestFailure(RuntimeError):
    pass


class DisplayServices:
    def __init__(self) -> None:
        self.cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        self.cg.CGMainDisplayID.restype = ctypes.c_uint32
        self.cg.CGDisplayIsActive.argtypes = [ctypes.c_uint32]
        self.cg.CGDisplayIsActive.restype = ctypes.c_bool
        self.cg.CGDisplayIsAsleep.argtypes = [ctypes.c_uint32]
        self.cg.CGDisplayIsAsleep.restype = ctypes.c_bool
        self.ds = ctypes.CDLL(
            "/System/Library/PrivateFrameworks/DisplayServices.framework/DisplayServices"
        )
        self.ds.DisplayServicesGetBrightness.argtypes = [
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_float),
        ]
        self.ds.DisplayServicesGetBrightness.restype = ctypes.c_int
        self.ds.DisplayServicesSetBrightness.argtypes = [ctypes.c_uint32, ctypes.c_float]
        self.ds.DisplayServicesSetBrightness.restype = ctypes.c_int
        self.display_id = int(self.cg.CGMainDisplayID())
        if not self.display_id:
            raise TestFailure("CGMainDisplayID returned 0")

    def active(self) -> bool:
        return bool(self.cg.CGDisplayIsActive(self.display_id))

    def asleep(self) -> bool:
        return bool(self.cg.CGDisplayIsAsleep(self.display_id))

    def get_brightness(self) -> float:
        value = ctypes.c_float(-1.0)
        rc = self.ds.DisplayServicesGetBrightness(self.display_id, ctypes.byref(value))
        if rc != 0 or not (0.0 <= value.value <= 1.0):
            raise TestFailure(
                f"DisplayServicesGetBrightness failed rc={rc} value={value.value}"
            )
        return float(value.value)

    def set_brightness(self, value: float) -> None:
        rc = self.ds.DisplayServicesSetBrightness(self.display_id, ctypes.c_float(value))
        if rc != 0:
            raise TestFailure(f"DisplayServicesSetBrightness({value}) failed rc={rc}")


def run(cmd, *, timeout=5.0):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"},
    )


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_props() -> dict:
    p = run([IOREG, "-r", "-n", "PhxAMDFB", "-l", "-w0"], timeout=5.0)
    if p.returncode != 0:
        raise TestFailure(f"ioreg PhxAMDFB failed: {p.stderr.strip()}")
    props = {}
    for line in p.stdout.splitlines():
        m = re.search(r'"([^"]+)"\s*=\s*(?:"([^"]*)"|([^"\n]+))', line)
        if not m:
            continue
        key = m.group(1)
        value = m.group(2) if m.group(2) is not None else m.group(3).strip()
        if key not in props:
            props[key] = value
    if "PhxFBBacklightDiag" not in props:
        raise TestFailure("PhxFBBacklightDiag not found on PhxAMDFB")
    return props


def parse_diag(text: str) -> dict:
    fields = {}
    for token in text.split():
        if "=" not in token:
            continue
        k, v = token.split("=", 1)
        if re.fullmatch(r"-?\d+", v):
            fields[k] = int(v)
        else:
            fields[k] = v
    for needed in ("user", "active", "pwr", "dim", "restores", "supzero"):
        if needed not in fields:
            raise TestFailure(f"PhxFBBacklightDiag missing {needed}: {text!r}")
    return fields


def snapshot() -> dict:
    props = read_props()
    diag = parse_diag(props["PhxFBBacklightDiag"])
    return {
        "time": _dt.datetime.now().isoformat(timespec="milliseconds"),
        "diag": diag,
        "diag_raw": props["PhxFBBacklightDiag"],
        "dark": props.get("PhxDark"),
        "last_param": props.get("PhxLastParam"),
        "last_value": props.get("PhxLastValue"),
        "trace": props.get("PhxTrace"),
        "hidpi_resume_pending": props.get("PhxFBHiDpiResumePending"),
        "hidpi_frames_latched": props.get("PhxFBHiDpiFramesLatched"),
    }


def sysctl_int(name: str) -> int:
    p = run([SYSCTL, "-n", name])
    if p.returncode != 0:
        raise TestFailure(f"sysctl {name} failed: {p.stderr.strip()}")
    return int(p.stdout.strip())


def wait_until(predicate, *, timeout: float, interval: float = 0.15, desc: str = ""):
    end = time.monotonic() + timeout
    last = None
    while time.monotonic() < end:
        try:
            last = snapshot()
            if predicate(last):
                return last
        except TestFailure:
            pass
        time.sleep(interval)
    raise TestFailure(f"timeout waiting for {desc}: last={last}")


def write_jsonl(handle, record: dict) -> None:
    handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    handle.flush()


def wake_display(ds: DisplayServices, events, label: str) -> None:
    # caffeinate -u declares user activity and wakes the display; try a few
    # times in case the first assertion races the display power transition.
    for attempt in range(4):
        proc = subprocess.Popen(
            [CAFFEINATE, "-u", "-t", "1"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
        )
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            proc.kill()
        time.sleep(0.15)
        if not ds.asleep():
            events.append({"event": "wake", "label": label, "attempt": attempt + 1, "asleep": False})
            return
        events.append({"event": "wake-retry", "label": label, "attempt": attempt + 1})
    raise TestFailure(f"display did not wake after caffeinate attempts ({label})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="directory for raw JSONL and pmset log (default: ~/gpu/test-results/backlight-sleep-<timestamp>)",
    )
    args = parser.parse_args()

    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = args.out_dir or (Path.home() / "gpu" / "test-results" / f"backlight-sleep-{stamp}")
    out_dir.mkdir(parents=True, exist_ok=True)
    events_path = out_dir / "events.jsonl"
    summary_path = out_dir / "summary.json"
    pmset_path = out_dir / "pmset.log"

    failures = []
    checks = []
    events = []

    def check(name: str, condition: bool, detail: str = "") -> bool:
        ok = bool(condition)
        checks.append({"name": name, "ok": ok, "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))
        if not ok:
            failures.append(f"{name}: {detail}")
        return ok

    events_f = events_path.open("w", encoding="utf-8")
    ds = None
    original_brightness = None
    try:
        # ---- environment / build checks ----
        if not LIVE_DRIVER.is_file():
            raise TestFailure(f"missing {LIVE_DRIVER}")
        live_sha = sha256(LIVE_DRIVER)
        check("driver binary is af491831", live_sha == EXPECTED_DRIVER_SHA, live_sha)
        loaded = run(["/usr/bin/kmutil", "showloaded"], timeout=10.0).stdout
        check("PhxAccel af491831 UUID loaded", EXPECTED_DRIVER_UUID in loaded and "com.luuumi.PhxAccel" in loaded)
        console_uid_text = run(["/usr/bin/stat", "-f", "%u", "/dev/console"]).stdout.strip()
        check(
            "running as console user",
            console_uid_text.isdigit() and int(console_uid_text) == os.getuid(),
            f"console_uid={console_uid_text} uid={os.getuid()}",
        )
        if console_uid_text.isdigit() and int(console_uid_text) != os.getuid():
            raise TestFailure("run this script as the logged-in console user")

        ds = DisplayServices()
        check("internal display present and awake", ds.active() and not ds.asleep())
        check("zerocopy enabled", sysctl_int("debug.phxfb_zerocopy") == 1)
        check("zero-copy faults are 0", sysctl_int("debug.phxfb_zc_faults") == 0)

        base = snapshot()
        baseline_user = base["diag"]["user"]
        baseline_restores = base["diag"]["restores"]
        original_brightness = ds.get_brightness()
        events.append({"event": "baseline", "snapshot": base, "brightness": original_brightness})
        print(f"baseline: diag={base['diag_raw']} brightness={original_brightness:.6f}")
        check("baseline display is powered and steady", base["diag"]["pwr"] == 1 and base["diag"]["dim"] == 0)
        check("baseline user target is non-minimal", baseline_user > 16, str(baseline_user))
        check("PhxDark is No at baseline", base["dark"] == "No", str(base["dark"]))

        # ---- brightness user-channel smoke test ----
        for level in BRIGHTNESS_LEVELS:
            target = level / 1024.0
            original_before = ds.get_brightness()
            ds.set_brightness(target)
            time.sleep(0.25)
            try:
                st = wait_until(
                    lambda s: abs(s["diag"]["user"] - level) <= 2
                    and s["diag"]["active"] == s["diag"]["user"]
                    and s["diag"]["dim"] == 0
                    and s["diag"]["pwr"] == 1,
                    timeout=3.0,
                    desc=f"user target {level}",
                )
                ok = True
                detail = f"diag={st['diag_raw']} last={st['last_param']}"
            except TestFailure as exc:
                st = snapshot()
                ok = False
                detail = str(exc)
            write_jsonl(events_f, {
                "event": "brightness-set",
                "target_level": level,
                "target_float": target,
                "before_float": original_before,
                "snapshot": st,
            })
            check(f"brightness set level {level} updates persistent user target", ok, detail)
            if ok and st.get("trace"):
                # The persistent channels are linear-brightness/usable-linear-brightness.
                check(
                    f"brightness level {level} used linear channel",
                    ("linear-brightness" in st["trace"]),
                    "trace=" + st["trace"][:160],
                )
            # verify readback from DisplayServices is near requested level
            try:
                rb = ds.get_brightness()
                check(
                    f"DisplayServices readback near level {level}",
                    abs(round(rb * 1024) - level) <= 4,
                    f"readback={rb:.6f} ({rb * 1024:.1f})",
                )
            except TestFailure as exc:
                check(f"DisplayServices readback near level {level}", False, str(exc))

        # restore original brightness and confirm the persistent target follows it
        orig_level = max(1, min(1024, round(original_brightness * 1024)))
        ds.set_brightness(original_brightness)
        try:
            st = wait_until(
                lambda s: abs(s["diag"]["user"] - orig_level) <= 3
                and s["diag"]["active"] == s["diag"]["user"]
                and s["diag"]["dim"] == 0,
                timeout=3.0,
                desc="restore original brightness",
            )
            check("restoring original brightness updates user target", True, st["diag_raw"])
            baseline_user = st["diag"]["user"]
        except TestFailure as exc:
            check("restoring original brightness updates user target", False, str(exc))
        write_jsonl(events_f, {"event": "brightness-restored", "snapshot": snapshot()})

        # ---- fade interruption / sleep-wake matrix ----
        prev_restores = snapshot()["diag"]["restores"]
        observed = {"fade": 0, "asleep": 0, "awake": 0}
        for idx, delay in enumerate(SLEEP_DELAYS, 1):
            before = snapshot()
            started = time.monotonic()
            p = run([PMSET, "displaysleepnow"], timeout=5.0)
            if p.returncode != 0:
                raise TestFailure(f"pmset displaysleepnow failed rc={p.returncode}: {p.stderr.strip()}")
            time.sleep(delay)
            at_wake = snapshot()
            state = "awake"
            if at_wake["diag"]["pwr"] == 0:
                state = "asleep"
            elif at_wake["diag"]["dim"] == 1 or at_wake["diag"]["active"] == 0:
                state = "fade"
            observed[state] += 1
            write_jsonl(events_f, {
                "event": "pre-wake",
                "cycle": idx,
                "delay_s": delay,
                "elapsed_s": round(time.monotonic() - started, 3),
                "state_at_wake": state,
                "snapshot": at_wake,
            })
            wake_display(ds, events, f"cycle-{idx}")
            try:
                final = wait_until(
                    lambda s: s["diag"]["pwr"] == 1
                    and s["diag"]["active"] == s["diag"]["user"]
                    and s["diag"]["dim"] == 0
                    and s["dark"] == "No"
                    and not ds.asleep(),
                    timeout=4.0,
                    desc=f"cycle {idx} settled after wake",
                )
                settled = True
                detail = final["diag_raw"]
            except TestFailure as exc:
                final = snapshot()
                settled = False
                detail = str(exc)
            cycle_ok = settled
            if settled:
                if final["diag"]["user"] != baseline_user:
                    cycle_ok = False
                    detail += f" user changed {baseline_user}->{final['diag']['user']}"
                if final["diag"]["active"] != baseline_user:
                    cycle_ok = False
                    detail += f" active!=user ({final['diag']['active']} vs {baseline_user})"
                if final["diag"]["dim"] != 0 or final["diag"]["pwr"] != 1:
                    cycle_ok = False
                    detail += " pwr/dim not steady"
                if final["dark"] != "No":
                    cycle_ok = False
                    detail += f" PhxDark={final['dark']}"
                if final["diag"]["restores"] < prev_restores:
                    cycle_ok = False
                    detail += " restores decreased"
                # A state that reached power-off must count a wake restore.
                if state == "asleep" and final["diag"]["restores"] <= prev_restores:
                    cycle_ok = False
                    detail += f" restores did not increase after sleep ({prev_restores}->{final['diag']['restores']})"
            write_jsonl(events_f, {
                "event": "post-wake",
                "cycle": idx,
                "delay_s": delay,
                "state_at_wake": state,
                "ok": cycle_ok,
                "snapshot": final,
                "detail": detail,
            })
            check(
                f"sleep interrupt cycle {idx} delay={delay:.2f}s state={state} restores original brightness",
                cycle_ok,
                detail,
            )
            prev_restores = max(prev_restores, final["diag"]["restores"])
            # small pause so WindowServer's lock/display state settles before next cycle
            time.sleep(0.4)

        check(
            "fade/sleep state was actually exercised",
            observed["asleep"] > 0 or observed["fade"] > 0,
            str(observed),
        )
        check("zero-copy faults still 0 after cycles", sysctl_int("debug.phxfb_zc_faults") == 0)
        check("zerocopy still enabled after cycles", sysctl_int("debug.phxfb_zerocopy") == 1)

    except TestFailure as exc:
        failures.append(str(exc))
        print(f"ERROR {exc}")
    except KeyboardInterrupt:
        failures.append("interrupted")
        print("INTERRUPTED")
    finally:
        # Always try to leave the user's brightness and display awake state intact.
        try:
            if ds is not None:
                if ds.asleep():
                    wake_display(ds, events, "finally")
                if original_brightness is not None:
                    ds.set_brightness(original_brightness)
                    time.sleep(0.25)
                    events.append({"event": "finally-restore", "brightness": original_brightness,
                                   "snapshot": snapshot()})
        except Exception as exc:  # noqa: BLE001
            failures.append(f"cleanup: {exc}")
            print(f"WARN cleanup: {exc}")
        try:
            pmset_log = run([PMSET, "-g", "log"], timeout=10.0).stdout
            pmset_path.write_text(pmset_log, encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"pmset log: {exc}")
        events_f.close()

    summary = {
        "time": _dt.datetime.now().isoformat(timespec="seconds"),
        "out_dir": str(out_dir),
        "checks": checks,
        "failures": failures,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nResult: {summary['checks_passed']}/{summary['checks_total']} checks passed")
    print(f"Artifacts: {out_dir}")
    if failures:
        print("Failures:")
        for failure in failures:
            print(" -", failure)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
