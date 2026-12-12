"""The offline variant must never write a real Steam tool or claim activation."""
import fcntl
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import stage_fxfg_guest_variant as tx
import test_fxfg_guest_candidate as cases


class VariantTests(unittest.TestCase):
    def setUp(self):
        fixture = cases.HeldCandidateTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root = fixture.root / "fxfg-guest-stage.fixture"
        self.source, self.reference = fixture.guest, fixture.reference
        self.payload = fixture.payload
        for name, value in (("guest_pins", fixture.payload), ("reference_pins", fixture.pair)):
            override = patch.object(tx.pins, name, return_value=value)
            override.start()
            self.addCleanup(override.stop)
        tx.operate("init", self.root)

    def stage(self):
        return tx.operate("stage", self.root, self.source, self.reference)

    def test_stage_reuse_and_restore_are_held(self):
        self.assertEqual(self.stage()["offlineAction"], "staged")
        first = (self.root / "candidate").stat().st_ino
        self.assertEqual(self.stage()["offlineAction"], "reused")
        held = tx.operate("rollback", self.root)
        self.assertFalse(held["staticCandidateSelected"])
        self.assertFalse(held["mayInstallOrActivate"])
        self.assertEqual(self.stage()["offlineAction"], "reused")
        self.assertEqual((self.root / "candidate").stat().st_ino, first)
        for pin in self.payload:
            self.assertEqual((self.root / "candidate" / pin.path).stat().st_mode & 0o777, 0o600)
            self.assertTrue((self.source / pin.path).exists())

    def test_wrong_pair_refuses_before_publication(self):
        pair = self.reference / "x86_64-unix/winemetal.so"
        pair.write_bytes(pair.read_bytes() + b"wrong")
        with self.assertRaisesRegex(ValueError, "size mismatch"):
            self.stage()
        self.assertFalse((self.root / "candidate").exists())
        self.assertEqual((self.root / "state.json").read_bytes(), tx.state_bytes(False))

    def test_prefer_old_commit_on_state_interruption(self):
        with patch.object(tx, "put_state", side_effect=OSError("simulated lost write")), self.assertRaises(OSError):
            self.stage()
        self.assertTrue((self.root / "candidate").exists())
        self.assertFalse(tx.operate("recover", self.root)["staticCandidateSelected"])
        self.assertEqual(self.stage()["offlineAction"], "reused")

    def test_discard_only_known_pending_and_refuse_unknown_link(self):
        pending = self.root / ".candidate.pending" / "x86_64-windows"
        pending.mkdir(parents=True, mode=0o700)
        pending.parent.chmod(0o700)
        child = pending / "d3d11.dll"
        protected = self.source / "x86_64-windows/d3d11.dll"
        child.symlink_to(protected)
        with self.assertRaises(OSError):
            tx.operate("recover", self.root)
        self.assertTrue(child.is_symlink())
        child.unlink()
        child.write_bytes(b"partial")
        child.chmod(0o600)
        self.assertEqual(tx.operate("recover", self.root)["offlineAction"], "recovered")
        self.assertFalse(pending.parent.exists())
        self.assertTrue(protected.exists())

    def test_refuse_unknown_metadata_and_active_lock(self):
        marker = self.root / "active"
        marker.write_text("unowned process")
        with self.assertRaisesRegex(ValueError, "unknown or active"):
            self.stage()
        marker.unlink()
        fd = os.open(self.root / "lock", os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                self.stage()
        finally:
            os.close(fd)
        bad = self.root / ".state.pending"
        bad.write_text("unknown")
        bad.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "unknown interrupted state"):
            tx.operate("recover", self.root)
        self.assertTrue(bad.exists())

    def test_steam_and_existing_nonowned_roots_are_refused(self):
        existing = self.root.parent / "steam" / "fxfg-guest-stage.protected"
        existing.parent.mkdir()
        with self.assertRaisesRegex(ValueError, "offline variant root"):
            tx.operate("init", existing)
        self.assertFalse(existing.exists())
        arbitrary = self.root.parent / "fxfg-guest-stage.arbitrary"
        arbitrary.mkdir(mode=0o700)
        with self.assertRaises(FileNotFoundError):
            tx.operate("rollback", arbitrary)


if __name__ == "__main__":
    unittest.main()
