#!/usr/bin/env python3
"""Unit tests for the NullArc staging/deployment tool (offline, no live writes)."""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import deploy


def make_macho_with_uuid(uuid: bytes) -> bytes:
    # Minimal 64-bit little-endian Mach-O header + one LC_UUID load command.
    header = struct.pack("<IiiIIII", 0xFEEDFACF, 0x01000007, 3, 2, 1, 24, 0)
    header += b"\0" * 4
    command = struct.pack("<II", 0x1B, 24) + uuid
    return header + command


class DeployTests(unittest.TestCase):
    def test_uuid_normalization_ignores_only_lc_uuid(self) -> None:
        a = make_macho_with_uuid(bytes.fromhex("00112233445566778899aabbccddeeff"))
        b = make_macho_with_uuid(bytes.fromhex("ffeeddccbbaa99887766554433221100"))
        self.assertEqual(deploy.macho_without_uuid(a), deploy.macho_without_uuid(b))
        c = bytearray(b)
        c[-20] ^= 0x01
        self.assertNotEqual(deploy.macho_without_uuid(a), deploy.macho_without_uuid(bytes(c)))

    def test_startup_bringup_target_matches_startup_script(self) -> None:
        # phx_v2_startup.py install_paths(): root + "/gpu/phxctl/phx_boot_bringup".
        self.assertEqual(
            str(deploy.LIVE_BOOT_BRINGUP_REL),
            "Users/Shared/phx-v2/gpu/phxctl/phx_boot_bringup",
        )

    def test_copyright_not_deployed(self) -> None:
        self.assertIn("copyright.txt", deploy.NON_DEPLOY_FIRMWARE)
        self.assertNotIn("vcn_4_0_2.bin", deploy.NON_DEPLOY_FIRMWARE)
        self.assertNotIn("gc_11_0_1_rlc.bin", deploy.NON_DEPLOY_FIRMWARE)

    def test_normalized_entry_uses_normalized_digest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            live = Path(td) / "live"
            target = live / "Library/Application Support/Nullarc/phx-vcnstage"
            target.parent.mkdir(parents=True)
            a = make_macho_with_uuid(bytes.fromhex("00112233445566778899aabbccddeeff"))
            b = make_macho_with_uuid(bytes.fromhex("ffeeddccbbaa99887766554433221100"))
            target.write_bytes(b)
            entry = {
                "target": "Library/Application Support/Nullarc/phx-vcnstage",
                "normalize_uuid": True,
                "sha256": hashlib.sha256(a).hexdigest(),
                "normalized_sha256": hashlib.sha256(deploy.macho_without_uuid(a)).hexdigest(),
            }
            self.assertEqual(deploy.expected_entry_digest(entry), entry["normalized_sha256"])
            state, detail = deploy.compare_entry(live, entry)
            self.assertEqual(state, "OK", detail)
            target.write_bytes(a)
            self.assertEqual(deploy.compare_entry(live, entry)[0], "OK")

    def test_bundle_files_status_and_trust_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            live = Path(td) / "live"
            bundle = live / "Library/Extensions/PhxAccel.kext"
            (bundle / "Contents/MacOS").mkdir(parents=True)
            exe = bundle / "Contents/MacOS/PhxAccel"
            info = bundle / "Contents/Info.plist"
            exe.write_bytes(b"exe")
            info.write_bytes(b"info")
            comp = {
                "target": "Library/Extensions/PhxAccel.kext",
                "executable": "Contents/MacOS/PhxAccel",
                "files": {
                    "Contents/MacOS/PhxAccel": hashlib.sha256(b"exe").hexdigest(),
                    "Contents/Info.plist": hashlib.sha256(b"info").hexdigest(),
                },
            }
            self.assertEqual(deploy.bundle_files_status(live, comp)[0], "OK")
            info.write_bytes(b"changed")
            self.assertEqual(deploy.bundle_files_status(live, comp)[0], "DIFF")
            info.unlink()
            self.assertEqual(deploy.bundle_files_status(live, comp)[0], "DIFF")

            import plistlib
            trust = live / "Library/Extensions/NMTrustList.kext/Contents"
            trust.mkdir(parents=True)
            cdhash = bytes.fromhex("ab" * 20)
            (trust / "Info.plist").write_bytes(plistlib.dumps({
                "IOKitPersonalities": {"NMTrustList": {"NMTrustCDHashes": [cdhash]}}
            }))
            self.assertEqual(deploy.trust_list_hashes(trust.parent), {cdhash.hex()})

    def test_file_compare_and_apply_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo_payload = tmp / "payload"
            (repo_payload / "runtime").mkdir(parents=True)
            candidate = repo_payload / "runtime" / "demo.sh"
            candidate.write_text("#!/bin/sh\necho new\n")
            candidate.chmod(0o755)
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
            manifest = {
                "schema": "test",
                "components": {
                    "runtime": {
                        "kind": "files",
                        "entries": [{
                            "path": "runtime/demo.sh",
                            "target": "Library/Application Support/Nullarc/demo.sh",
                            "mode": 0o755,
                            "normalize_uuid": False,
                            "sha256": digest,
                        }],
                    }
                },
            }
            live = tmp / "live"
            target = live / "Library/Application Support/Nullarc/demo.sh"
            target.parent.mkdir(parents=True)
            target.write_text("old\n")
            target.chmod(0o755)
            comp = manifest["components"]["runtime"]
            self.assertTrue(deploy.compare_component(live, tmp, comp)[0][1].startswith("DIFF"))
            args = type("Args", (), {
                "gpu_root": tmp,
                "live_root": live,
                "components": ["runtime"],
                "apply": True,
            })()
            # install a fake payload manifest at tmp/payload/manifest.json
            (repo_payload / "manifest.json").write_text(json.dumps(manifest))
            shutil.move(str(repo_payload), str(tmp / "payload"))
            self.assertEqual(deploy.cmd_apply(args), 0)
            self.assertIn("new", target.read_text())
            self.assertTrue(deploy.compare_component(live, tmp, comp)[0][1].startswith("OK"))
            backup = next((tmp / "backups").glob("deploy-*"))
            rb = type("Args", (), {
                "gpu_root": tmp,
                "live_root": live,
                "backup_dir": backup,
                "apply": True,
            })()
            self.assertEqual(deploy.cmd_rollback(rb), 0)
            self.assertIn("old", target.read_text())


if __name__ == "__main__":
    unittest.main()
