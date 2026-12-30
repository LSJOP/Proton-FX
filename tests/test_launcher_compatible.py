import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import launcher_compatible as runtime


class LauncherCompatible(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.steam = Path(folder.name).resolve()
        self.root = self.steam / "compatibilitytools.d" / runtime.TOOL
        self.root.mkdir(parents=True)
        self.data = self.steam / runtime.TITLE_DATA
        self.bin = self.data / runtime.SYSTEM32
        self.bin.mkdir(parents=True)
        (self.data / "tracked_files").write_text(
            "drive_c/windows/system32/dxgi.dll\ndrive_c/windows/system32/d3d11.dll\n")
        self.sources = {"dxgi.dll": b"fresh", "d3d11.dll": b"official"}
        for name in self.sources:
            (self.bin / name).write_bytes(b"old")

    def test_cold_boot_probe_is_busy_even_before_ntdll(self):
        proc = self.steam / "5304"
        proc.mkdir()
        comm = proc / "comm"
        maps = proc / "maps"
        maps.write_text("0-1 r-xp 0 0 1 " + str(self.root / runtime.LIB / "i386-unix/wine64"))
        with patch.object(Path, "glob", return_value=[comm]):
            for name in ("wine64", "wine", "wineserver", "winedevice.exe"):
                comm.write_text(name)
                self.assertEqual(runtime.pending_wine(), 5304)
                with self.assertRaises(runtime.Refused):
                    runtime.idle()
            maps.write_text("0-1 r-xp 0 0 1 /game/helldivers2.exe")
            with self.assertRaises(runtime.Refused):
                runtime.prepare_idle()
            maps.write_text("")
            comm.write_text("start_protected")
            with self.assertRaises(runtime.Refused):
                runtime.prepare_idle()

    def test_prepare_rechecks_after_probe_and_refuses_timeout(self):
        poller = Mock()
        with patch.object(runtime.os, "pidfd_open", create=True, return_value=23), \
             patch.object(runtime.os, "close") as close, patch.object(runtime.select, "poll", return_value=poller):
            poller.poll.return_value = [(23, runtime.select.POLLIN)]
            with patch.object(runtime, "pending_wine", side_effect=[5304, 5400, None]):
                runtime.prepare_idle()
            self.assertEqual(close.call_count, 2)
            with patch.object(runtime, "pending_wine", side_effect=[5304, runtime.Refused]), self.assertRaises(runtime.Refused):
                runtime.prepare_idle()
            poller.poll.return_value = []
            with patch.object(runtime, "pending_wine", return_value=5304), self.assertRaises(runtime.Refused):
                runtime.prepare_idle()
            self.assertEqual(close.call_count, 4)

    def test_repair_only_when_idle_and_only_tracked_dependencies(self):
        settings = self.data / "settings"
        settings.write_bytes(b"saved")
        with self.assertRaises(runtime.PrefixError):
            runtime.reconcile_prefix(self.root, self.data, self.sources, False)
        with patch.object(runtime, "title_idle", side_effect=runtime.Refused), self.assertRaises(runtime.PrefixError):
            runtime.reconcile_prefix(self.root, self.data, self.sources, True)
        self.assertEqual((self.bin / "dxgi.dll").read_bytes(), b"old")
        self.assertEqual(runtime.reconcile_prefix(self.root, self.data, self.sources, True), "repaired")
        self.assertEqual(runtime.reconcile_prefix(self.root, self.data, self.sources, False), "ready")
        self.assertEqual(settings.read_bytes(), b"saved")

    def test_prefix_undo_after_failed_verification(self):
        original = runtime.prefix_repairs
        with patch.object(runtime, "prefix_repairs", side_effect=[
                original(self.root, self.data, self.sources), original(self.root, self.data, self.sources),
                runtime.Refused]), self.assertRaises(runtime.PrefixError):
            runtime.reconcile_prefix(self.root, self.data, self.sources, True)
        for name in self.sources:
            self.assertEqual((self.bin / name).read_bytes(), b"old")

    def test_invalid_receipt_does_not_authorize_replacement(self):
        receipt = self.root / runtime.RECEIPT
        receipt.write_text(json.dumps(dict(schema=2, version=runtime.version(), tool=runtime.TOOL,
                                           sha256={"run-proton-fx": hashlib.sha256(b"bad").hexdigest()})))
        with self.assertRaises(runtime.Refused):
            runtime.snapshot(self.root)
        receipt.unlink()
        receipt.symlink_to(self.data / "tracked_files")
        with self.assertRaises(runtime.Refused):
            runtime.snapshot(self.root)

    def test_tool_exchange_undo_and_no_overwrite_on_initial_install(self):
        incoming = self.steam / "incoming"
        for prior, flags in ((None, 1), (object(), 2)):
            with patch.object(runtime, "rename") as move, self.assertRaises(runtime.Refused):
                runtime.replace_checked(self.root, incoming, prior, lambda: runtime.require(False))
            self.assertEqual([c.args for c in move.call_args_list],
                             [(incoming, self.root, flags), (self.root, incoming, flags)])

    def test_untracked_symlink_is_never_followed(self):
        leaf = self.bin / "winemetal.dll"
        dest = self.data / "settings"
        dest.write_bytes(b"saved")
        leaf.symlink_to(dest)
        with self.assertRaises(runtime.PrefixError):
            runtime.reconcile_prefix(self.root, self.data, {"winemetal.dll": b"new"}, True)
        self.assertEqual(dest.read_bytes(), b"saved")
        self.assertTrue(leaf.is_symlink())


if __name__ == "__main__":
    unittest.main()
