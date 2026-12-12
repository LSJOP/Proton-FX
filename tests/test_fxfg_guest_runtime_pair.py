"""Synthetic PE/ELF identities, not runnable component artifacts."""
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fxfg_guest_runtime_pair as pair
from fxfg_guest_seqpacket import Refused


def fixture():
    pe = bytearray(80)
    pe[:2] = b"MZ"
    pe[60:64] = (64).to_bytes(4, "little")
    pe[64:70] = b"PE\0\0\x64\x86"
    elf = bytearray(80)
    elf[:7] = b"\x7fELF\x02\x01\x01"
    elf[16:20] = b"\x03\x00\x3e\x00"
    return pair.VerifiedPairInput(bytes(pe), bytes(elf), hashlib.sha256(pe).hexdigest(), hashlib.sha256(elf).hexdigest())


@unittest.skipUnless(sys.platform == "linux", "requires Linux atomic RENAME_NOREPLACE")
class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.input = fixture()

    def test_pair_commits_as_one_private_tree(self):
        pair.stage_pair(self.root, self.input)
        tree = self.root / "companion"
        self.assertEqual((tree / "fxfg_window_v1.dll").read_bytes(), self.input.pe)
        self.assertEqual((tree / "fxfg_window_v1.so").read_bytes(), self.input.unix)
        self.assertEqual(tree.stat().st_mode & 0o777, 0o700)
        self.assertFalse((self.root / ".companion-pending").exists())

    def test_digest_failure_mutates_nothing(self):
        with self.assertRaises(Refused):
            pair.stage_pair(self.root, replace(self.input, pe_sha256="1"*64))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_wrong_machine_with_matching_digest_refused(self):
        wrong = b"MZ" + b"\0"*70
        with self.assertRaises(Refused):
            pair.stage_pair(self.root, replace(self.input, pe=wrong, pe_sha256=hashlib.sha256(wrong).hexdigest()))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_final_tree_never_replaced(self):
        tree = self.root / "companion"
        tree.mkdir()
        (tree / "keep").touch()
        with self.assertRaises(Refused):
            pair.stage_pair(self.root, self.input)
        self.assertTrue((tree / "keep").exists())

    def test_write_failure_never_publishes_partial_pair(self):
        original = pair._write
        def broken(parent, name, data):
            if name.endswith(".so"):
                raise OSError("simulated failure")
            return original(parent, name, data)
        with patch.object(pair, "_write", side_effect=broken):
            with self.assertRaises(OSError):
                pair.stage_pair(self.root, self.input)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_refuses_shared_directory(self):
        self.root.chmod(0o755)
        with self.assertRaises(Refused):
            pair.stage_pair(self.root, self.input)
        self.assertEqual(list(self.root.iterdir()), [])


    def test_no_replace_even_when_destination_arrives_at_commit(self):
        original = pair._publish
        final = self.root / "companion"

        def competing(root, pending, name):
            final.mkdir()
            self.before = final.stat().st_ino
            return original(root, pending, name)

        with patch.object(pair, "_publish", side_effect=competing):
            with self.assertRaises(FileExistsError):
                pair.stage_pair(self.root, self.input)
        self.assertEqual(final.stat().st_ino, self.before)
        self.assertEqual(list(final.iterdir()), [])
        self.assertFalse((self.root / ".companion-pending").exists())
