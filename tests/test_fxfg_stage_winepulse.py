"""Offline tests for provenance-bound WinePulse staging, without touching Steam."""
from pathlib import Path
import json
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from protonfx_version import sha256
import stage_compatible_candidate as staging


def elf(machine, tail):
    header = bytearray(64)
    header[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<H", header, 18, machine)
    return header + tail


def pe():
    header = bytearray(96)
    header[:2] = b"MZ"
    struct.pack_into("<I", header, 0x3c, 80)
    header[80:84] = b"PE\0\0"
    struct.pack_into("<H", header, 84, 0x8664)
    return header


class PinnedPulseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.base = self.root / "compatible"
        self.original = self.base / staging.WINEPULSE
        self.original.parent.mkdir(parents=True)
        self.original.write_bytes(elf(62, b"original"))
        self.artifact = self.root / "artifact"
        self.artifact.mkdir()
        self.incoming = self.artifact / "winepulse.so"
        self.incoming.write_bytes(elf(62, b"candidate"))
        self.wine_commit = staging.FXFG_PULSE["wine_commit"]
        pins = {
            "original_sha256": sha256(self.original),
            "candidate_sha256": sha256(self.incoming),
        }
        for filename, pin in (
            ("source.tar.gz", "source_archive_sha256"),
            ("source.txt", "source_receipt_sha256"),
            ("elf.txt", "elf_report_sha256"),
        ):
            reference = self.artifact / filename
            reference.write_bytes(filename.encode())
            pins[pin] = sha256(reference)
        self.pins = patch.dict(staging.FXFG_PULSE, pins)
        self.pins.start()
        self.addCleanup(self.pins.stop)

    def test_pinned_original_and_candidate(self):
        original = self.original.read_bytes()
        self.assertEqual(staging.verify_winepulse(self.base, self.incoming, self.wine_commit), self.incoming)
        self.assertEqual(self.original.read_bytes(), original)

    def test_wrong_wine_source(self):
        with self.assertRaisesRegex(ValueError, "different Wine source"):
            staging.verify_winepulse(self.base, self.incoming, "0" * 40)

    def test_changed_original_or_payload(self):
        pinned_payload = self.incoming.read_bytes()
        self.incoming.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            staging.verify_winepulse(self.base, self.incoming, self.wine_commit)
        self.incoming.write_bytes(pinned_payload)
        self.original.write_bytes(b"unknown-stock")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            staging.verify_winepulse(self.base, self.incoming, self.wine_commit)

    def test_no_alias_or_non_x86_64_even_if_hash_matches(self):
        alias = self.root / "alias.so"
        alias.symlink_to(self.incoming)
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            staging.verify_winepulse(self.base, alias, self.wine_commit)
        self.incoming.write_bytes(elf(183, b"wrong-arch"))
        with patch.dict(staging.FXFG_PULSE, {"candidate_sha256": sha256(self.incoming)}):
            with self.assertRaisesRegex(ValueError, "architecture"):
                staging.verify_winepulse(self.base, self.incoming, self.wine_commit)

    def test_artifact_refuses_missing_or_changed_source(self):
        self.assertEqual(staging.verify_winepulse_artifact(self.artifact), self.incoming)
        source = self.artifact / "source.tar.gz"
        source.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            staging.verify_winepulse_artifact(self.artifact)
        source.unlink()
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            staging.verify_winepulse_artifact(self.artifact)

    def test_stage_only_updates_new_tree_and_attests_exact_payload(self):
        fx_commit = "abc"
        ntdll = "old-ntdll"
        dxmt = self.root / "dxmt"
        (dxmt / "x86_64-windows").mkdir(parents=True)
        (dxmt / "x86_64-unix").mkdir()
        (self.base / "tool" / staging.DXVK).mkdir(parents=True)
        for name in (*staging.NATIVE_DLLS, "winemetal.dll"):
            (dxmt / "x86_64-windows" / name).write_bytes(pe())
        (dxmt / staging.UNIX_METAL).write_bytes(elf(62, b"metal"))
        dxmt_receipt = dxmt / "receipt.json"
        dxmt_receipt.write_text(json.dumps({
            "build": {"fx": {"commit": fx_commit}},
            "sha256": {f"x86_64-windows/{name}": sha256(dxmt / "x86_64-windows" / name)
                       for name in (*staging.NATIVE_DLLS, "winemetal.dll")},
        }))
        lock = {"wine": {"commit": self.wine_commit, "tested_ntdll_sha256": ntdll},
                "fx": {"commit": fx_commit, "dxmt_source_sha256": {
                    staging.UNIX_METAL: sha256(dxmt / staging.UNIX_METAL)}}}
        initial = {"sha256": {f"tool/{staging.MODULE}": ntdll}}
        before = self.original.read_bytes()
        unselected = self.root / "without"
        selected = self.root / "new-variant"
        with patch.object(staging, "manifest", return_value=lock), \
             patch.object(staging, "check", side_effect=lambda _: json.loads(json.dumps(initial))):
            staging.stage(self.base, unselected, dxmt, sha256(dxmt_receipt))
            result = staging.stage(self.base, selected, dxmt, sha256(dxmt_receipt), fxfg_pulse=self.artifact)
        self.assertEqual(self.original.read_bytes(), before)
        self.assertEqual((unselected / staging.WINEPULSE).read_bytes(), before)
        self.assertEqual((selected / staging.WINEPULSE).read_bytes(), self.incoming.read_bytes())
        self.assertEqual(result["sha256"][staging.WINEPULSE], sha256(self.incoming))
        self.assertEqual(result["fxfg_winepulse_candidate"]["source_commit"], staging.FXFG_PULSE["source_commit"])


if __name__ == "__main__":
    unittest.main()
