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
import fxfg_ci_delivery as ci
sys.path.pop(0)


class Provision(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()

    def test_input_lock_and_reproducible_dispatch(self):
        release = (ROOT / "manifests/fxfg-release.json").read_bytes()
        self.assertIn(sha256(release).hexdigest(), (ROOT / "scripts/fxfg_delivery.swift").read_text())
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

    def test_delivery_refuses_different_profile_and_stale_inventory(self):
        release = (ROOT / "manifests/fxfg-release.json").read_bytes()
        lock = ci.compatible_lock()
        p = self.base / "Compatible"
        p.mkdir()
        (p / "release.json").write_bytes(release + b" ")
        with self.assertRaises(ValueError):
            ci.release_lock(self.base, {}, lock)
        (p / "release.json").write_bytes(release)
        with self.assertRaises(ValueError):
            ci.release_lock(self.base, {}, dict(lock, installedInventorySHA256="0" * 64))
        with self.assertRaises(ValueError):
            ci.release_lock(self.base, {"releaseIntent": "hd2fxnative-beta.8-experimental"}, lock)
