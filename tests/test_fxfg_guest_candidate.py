"""Verify the held Guest staging boundary without real binaries or a Guest."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_fxfg_guest_candidate as cap


def elf():
    value = bytearray(64)
    value[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHI", value, 16, 3, 62, 1)
    return bytes(value)


def pe(builtin):
    value = bytearray(170)
    value[:2] = b"MZ"
    struct.pack_into("<I", value, 60, 120)
    if builtin:
        value[64:80] = b"Wine builtin DLL"
    value[120:126] = b"PE\x00\x00\x64\x86"
    struct.pack_into("<HH", value, 142, 0x2000, 0x20b)
    return bytes(value)


class HeldCandidateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.guest = self.root / "guest"
        self.reference = self.root / "reference"
        self.data = cap.pinned_manifest()
        self.payload = self.fixture(cap.guest_pins(self.data), self.guest)
        self.pair = self.fixture(cap.reference_pins(self.data), self.reference)

    def fixture(self, pins, root):
        checked = []
        for pin in pins:
            content = elf() if pin.format.endswith("-elf-x86_64") else pe(pin.format.startswith("wine-builtin"))
            path = root / pin.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            checked.append(replace(pin, size=len(content), sha256=hashlib.sha256(content).hexdigest()))
        return checked

    def test_verified_reference_cannot_authorize_anything(self):
        with patch.object(cap, "guest_pins", return_value=self.payload), patch.object(cap, "reference_pins", return_value=self.pair):
            outcome = cap.verify(self.guest, self.reference)
        self.assertEqual(outcome["verifiedCandidateFiles"], 4)
        self.assertTrue(outcome["sealedFXReferencePairVerified"])
        self.assertFalse(outcome["mayInstallOrActivate"])
        self.assertFalse(outcome["selectedCompatiblePairAttested"])
        self.assertFalse(outcome["productionWindowAttested"])

    def test_reference_must_never_be_added_to_guest_payload(self):
        (self.guest / "x86_64-windows/winemetal.dll").write_bytes(pe(True))
        with self.assertRaisesRegex(ValueError, "unexpected candidate payload"):
            cap.verify_tree(self.guest, self.payload, require_exact=True)

    def test_rejects_same_size_tamper_and_wrong_pe_kind(self):
        path = self.guest / "x86_64-unix/winepulse.so"
        content = bytearray(elf())
        content[-1] ^= 1
        path.write_bytes(content)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            cap.verify_tree(self.guest, self.payload, require_exact=True)
        path.write_bytes(elf())
        (self.guest / "x86_64-windows/d3d11.dll").write_bytes(pe(False))
        with self.assertRaisesRegex(ValueError, "binary header"):
            cap.verify_tree(self.guest, self.payload, require_exact=True)

    def test_rejects_symlink_and_hardlink(self):
        path = self.guest / "x86_64-unix/winepulse.so"
        source = self.root / "source"
        path.rename(source)
        path.symlink_to(source)
        with self.assertRaises(OSError):
            cap.verify_tree(self.guest, self.payload, require_exact=True)
        path.unlink()
        os.link(source, path)
        with self.assertRaisesRegex(ValueError, "link count"):
            cap.verify_tree(self.guest, self.payload, require_exact=True)

    def test_manifest_cannot_erase_held_gate(self):
        modified = self.root / "mutated.json"
        raw = cap.MANIFEST.read_bytes().replace(b"held-unverified", b"verified")
        modified.write_bytes(raw)
        with patch.object(cap, "MANIFEST", modified), self.assertRaisesRegex(ValueError, "pinned reviewed"):
            cap.pinned_manifest()


if __name__ == "__main__":
    unittest.main()
