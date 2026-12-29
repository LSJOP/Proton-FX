"""Release input reproducibility and failure windows in the existing Guest installer."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_fxfg_entry as builder
import fxfg_provision as installer
import package_compatible_beta as ci
sys.path.pop(0)


class Provision(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()

    def test_input_lock_and_reproducible_dispatch(self):
        release = (ROOT / "manifests/fxfg-release.json").read_bytes()
        self.assertEqual(sha256(release).hexdigest(), ci.delivery_lock()["files"][ci.LOCK])
        binding = json.loads(release)
        lock = ci.compatible_lock()
        self.assertEqual(lock["installedInventorySHA256"], binding["inventory"])
        self.assertEqual(binding["compatibleVersion"], lock["version"])
        for name, pair in lock["layer"].items():
            self.assertEqual(binding["pins"]["Compatible/renderer/" + name], pair["source"])
        archive = self.base / "dispatch.pyz"
        builder.build(archive, release=True)
        self.assertEqual(binding["pins"]["Guest/dispatch.pyz"], sha256(archive.read_bytes()).hexdigest())
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(json.loads(z.read("release.json"))["installerSHA256"],
                             binding["pins"]["Compatible/installer.tar.gz"])
            self.assertEqual(z.read("__main__.py"), (ROOT / "scripts/fxfg_provision.py").read_bytes())
            self.assertTrue(installer.HELPERS <= set(z.namelist()))

    def proc(self, pid, comm, maps=""):
        directory = self.base / str(pid)
        directory.mkdir(exist_ok=True)
        (directory / "maps").write_text(maps)
        (directory / "comm").write_text(comm)
        return directory / "comm"

    def test_idle_does_not_wait_or_inspect_probe_maps_again(self):
        with patch.object(installer.entry, "idle") as idle, patch.object(installer, "pending_wine") as retry:
            installer.prepare_idle()
            idle.assert_called_once()
            retry.assert_not_called()

    def test_cold_probe_exit_rechecks_all_processes_with_one_deadline(self):
        first = self.proc(3833, "wine", "0000 r-xp 0000 00:00 1 /probe/ntdll.so")
        second = self.proc(3997, "wine64", "0000 r-xp 0000 00:00 2 /probe/ntdll.so")
        scans = [[first], [first], [second], [second], []]
        with patch.object(Path, "glob", side_effect=scans) as scan, \
                patch.object(installer.os, "pidfd_open", side_effect=[91, 92], create=True) as opened, \
                patch.object(installer.os, "close") as close, patch.object(installer.select, "poll") as poll, \
                patch.object(installer.time, "monotonic", side_effect=[0, 0, 0, 36, 36]):
            poll.return_value.poll.side_effect = [[(91, installer.select.POLLIN)], [(92, installer.select.POLLIN)]]
            installer.prepare_idle()
            self.assertEqual(scan.call_count, 5)
            self.assertEqual([c.args for c in opened.call_args_list], [(3833,), (3997,)])
            self.assertEqual([c.args for c in poll.return_value.poll.call_args_list], [(45000,), (9000,)])
            self.assertEqual([c.args for c in close.call_args_list], [(91,), (92,)])

    def test_probe_exit_never_overrides_a_game_or_an_unverified_session(self):
        probe = self.proc(3833, "wine", "0000 r-xp 0000 00:00 1 /probe/ntdll.so")
        for name in ("helldivers2.exe", "reaper", "start_protected", "run-proton-fx", "wineserver", "proton"):
            game = self.proc(4000, name)
            with self.subTest(name=name), patch.object(Path, "glob", return_value=[probe, game]), \
                    patch.object(installer.os, "pidfd_open", create=True) as opened:
                with self.assertRaises(installer.guest.Refused):
                    installer.prepare_idle()
                opened.assert_not_called()
        game = self.proc(4000, "helldivers2.exe")
        with patch.object(Path, "glob", side_effect=[[probe], [probe], [game], [game]]), \
                patch.object(installer.os, "pidfd_open", return_value=91, create=True), \
                patch.object(installer.os, "close"), patch.object(installer.select, "poll") as poll:
            poll.return_value.poll.return_value = [(91, installer.select.POLLIN)]
            with self.assertRaises(installer.guest.Refused):
                installer.prepare_idle()
        for maps in ("unknown", "/proton-fx/fxfg/temp/ntdll.so", "/probe/ntdll.so /game/helldivers2.exe"):
            unknown = self.proc(4001, "wine", maps)
            with self.subTest(maps=maps), patch.object(Path, "glob", return_value=[unknown]), \
                    patch.object(installer.os, "pidfd_open", create=True) as opened:
                with self.assertRaises(installer.guest.Refused):
                    installer.prepare_idle()
                opened.assert_not_called()

    def test_timeout_or_bad_pidfd_fails_closed(self):
        for events in ([], [(91, installer.select.POLLERR)], [(92, installer.select.POLLIN)],
                       [(91, installer.select.POLLNVAL | installer.select.POLLIN)]):
            with self.subTest(events=events), patch.object(installer.entry, "idle", side_effect=installer.guest.Refused), \
                    patch.object(installer, "pending_wine", return_value=3833), \
                    patch.object(installer.os, "pidfd_open", return_value=91, create=True), \
                    patch.object(installer.os, "close") as close, patch.object(installer.select, "poll") as poll:
                poll.return_value.poll.return_value = events
                with self.assertRaises(installer.guest.Refused):
                    installer.prepare_idle()
                close.assert_called_once_with(91)

    def test_exit_before_pidfd_creation_requires_a_fresh_idle_check(self):
        with patch.object(installer.entry, "idle", side_effect=[installer.guest.Refused(), None]) as idle, \
                patch.object(installer, "pending_wine", return_value=3833), \
                patch.object(installer.os, "pidfd_open", side_effect=ProcessLookupError, create=True):
            installer.prepare_idle()
            self.assertEqual(idle.call_count, 2)

    def test_exchange_failure_restores_exact_previous(self):
        root, new = self.base / "root", self.base / "new"
        root.mkdir()
        new.mkdir()
        prior, candidate = root.stat().st_ino, new.stat().st_ino

        def exchange(old, incoming):
            spare = self.base / "test-spare"
            old.rename(spare)
            incoming.rename(old)
            spare.rename(incoming)

        def failed_check():
            self.assertEqual(root.stat().st_ino, candidate)
            raise installer.guest.Refused()

        with patch.object(installer.entry, "exchange", side_effect=exchange) as swap:
            with self.assertRaises(installer.guest.Refused):
                installer.replace_checked(root, new, prior, failed_check)
            self.assertEqual(swap.call_count, 2)
            self.assertEqual(root.stat().st_ino, prior)
            self.assertEqual(new.stat().st_ino, candidate)
            installer.replace_checked(root, new, prior, lambda: None)
            self.assertEqual(root.stat().st_ino, candidate)
            self.assertEqual(new.stat().st_ino, prior)

    def test_unmanaged_and_symlink_slots_are_never_replaced(self):
        root = self.base / "unmanaged"
        root.mkdir()
        alias = self.base / "alias"
        alias.symlink_to(root)
        with self.assertRaises(FileNotFoundError):
            installer.snapshot(root, ci.compatible_lock())
        with self.assertRaises(installer.guest.Refused):
            installer.snapshot(alias, ci.compatible_lock())
        self.assertTrue(root.is_dir())
        self.assertTrue(alias.is_symlink())

    def test_reject_unrecognized_receipt_and_modified_installer(self):
        root = self.base
        receipt = dict(schema=2, tool=installer.guest.TOOL, version="0.3.2", sha256={})
        (root / installer.entry.RECEIPT).write_text(json.dumps(receipt))
        with self.assertRaises(installer.guest.Refused):
            installer.snapshot(root, ci.compatible_lock())
        (root / "Compatible").mkdir()
        (root / "Compatible/installer.tar.gz").write_bytes(b"altered")
        with patch.object(installer.subprocess, "run") as run:
            with self.assertRaises(installer.guest.Refused):
                installer.build_base(root, root, {"installerSHA256": "0" * 64}, None)
            run.assert_not_called()

    def test_official_layer_does_not_authorize_legacy_host(self):
        import hashlib
        proof = self.base / "renderer"
        proof.write_bytes(b"verified")
        pin = hashlib.sha256(b"verified").hexdigest()
        installer.verify_layer(self.base, {"renderer": pin})
        with self.assertRaises(installer.guest.Refused):
            installer.verify_layer(self.base, {"renderer": "0" * 64})
        self.assertEqual(set(installer.OFFICIAL_LAYER), set(installer.retained.SOURCES))
        self.assertEqual(len(installer.OFFICIAL_LAYER), 5)
        self.assertNotEqual(installer.OFFICIAL_LAYER, installer.retained.SOURCES)
        self.assertNotIn(installer.BUNDLED_BASE, ci.compatible_lock()["baseInventorySHA256"].values())

    def test_plain_check_cannot_arm_or_issue_a_guest_variant(self):
        archive = self.base / "dispatch.pyz"
        builder.build(archive, release=True)
        inventory = ci.compatible_lock()["installedInventorySHA256"]
        guest = installer.guest
        with patch.object(installer.beta, "sealed", return_value=self.base), \
                patch.object(guest, "check_boot"), patch.object(guest, "runtime", return_value=self.base), \
                patch.object(installer, "snapshot"), patch.object(installer, "check_install") as check, \
                patch.object(guest, "reconcile_prefix", return_value="ready"), \
                patch.object(guest, "main", side_effect=AssertionError("FXFG dispatch")), \
                patch.object(guest, "cache_dir", side_effect=AssertionError("FXFG cache")), \
                patch.object(installer, "checked_variant", side_effect=AssertionError("FXFG variant")), \
                patch.object(sys, "argv", [str(archive), "check-compatible", "boot", inventory]):
            self.assertEqual(installer.main(), dict(boot="boot", inventory=inventory, prefix="ready"))
            self.assertIs(check.call_args.args[-1], installer.OFFICIAL_LAYER)
            sys.argv[-1] = "0" * 64
            with self.assertRaises(guest.Refused):
                installer.main()
            check.assert_called_once()

    def test_plain_prepare_preserves_existing_install_and_never_stages_a_variant(self):
        guest = installer.guest
        root = self.base / "compatibilitytools.d" / guest.TOOL
        root.mkdir(parents=True)
        lock = ci.compatible_lock()
        pin = lock["installedInventorySHA256"]
        with patch.object(installer, "verify_layer") as layer, patch.object(guest, "check_boot"), \
                patch.object(guest, "runtime", return_value=self.base), patch.object(installer, "prepare_idle"), \
                patch.object(installer, "snapshot", return_value=(123, b"original")), \
                patch.object(installer, "check_install") as check, patch.object(installer.entry, "idle"), \
                patch.object(guest, "title_idle"), patch.object(guest, "reconcile_prefix", return_value="ready"), \
                patch.object(guest, "cache_dir", side_effect=AssertionError("FXFG cache")), \
                patch.object(installer, "build_base", side_effect=AssertionError("redeployed")), \
                patch.object(installer, "checked_variant", side_effect=AssertionError("FXFG variant")):
            result = installer.prepare(root, None, "boot", pin, lock, {}, {}, self.base, plain=True)
            self.assertEqual(result, dict(boot="boot", inventory=pin, prefix="ready"))
            layer.assert_called_once_with(self.base, installer.OFFICIAL_LAYER)
            self.assertEqual(check.call_count, 2)
            self.assertTrue(all(c.args[-1] is installer.OFFICIAL_LAYER for c in check.call_args_list))
            with self.assertRaises(guest.Refused):
                installer.prepare(root, None, "boot", "0" * 64, lock, {}, {}, self.base, plain=True)

    def test_delivery_refuses_different_profile_and_stale_inventory(self):
        release = (ROOT / "manifests/fxfg-release.json").read_bytes()
        lock = ci.compatible_lock()
        pin = ci.delivery_lock()
        with self.assertRaises(ValueError):
            ci.validate_locks(pin, lock, release + b" ")
        with self.assertRaises(ValueError):
            ci.validate_locks(pin, dict(lock, installedInventorySHA256="0" * 64), release)
        with self.assertRaises(ValueError):
            ci.validate_locks(pin, dict(lock, version="0.3.3-beta.1"), release)
