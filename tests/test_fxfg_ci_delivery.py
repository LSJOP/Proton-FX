"""Public export routing only. No credentials or signature fixture."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import fxfg_ci_delivery as ci


class Delivery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name).resolve() / "out"
        self.root = self.out.parent / "delivery"
        self.guest = self.root / "payload/Guest"
        self.guest.mkdir(parents=True)
        self.source = "a" * 40
        for name in ("approval.json", "evidence.json", "fxfg-public.raw", "owner-receive-public.pem"):
            (self.root / name).write_bytes(b"invalid")
        self.pin = hashlib.sha256(b"invalid").hexdigest()
        self.feed = {"component": {"sourceCommit": self.source, "version": "0.1.0-beta.1",
                     "protonMode": "proton-fx-compatible-reclaim", "graphicsMode": "dx11-dxmt",
                     "channel": "beta"}}
        lock = ci.compatible_lock()
        self.feed["component"].update(channel="beta", fxVersion=lock["fxVersion"], fxBuild=lock["fxVersion"],
                                      fxGitCommit=lock["fxCommit"][:10], officialWMTRSHA256=lock["officialWMTRSHA256"])
        (self.guest / "compatibility.json").write_text(json.dumps(lock["guest"], sort_keys=True, separators=(",", ":")) + "\n")
        (self.root / "feed.json").write_text(json.dumps(self.feed))

    def stage(self, signed=False):
        with patch.object(ci, "PUBLIC", self.pin):
            ci.stage(self.root, self.out, self.source, self.pin, "verifier", signed)

    def test_missing_dispatch_and_wrong_approval(self):
        with self.assertRaises(ValueError):
            self.stage()
        (self.guest / "dispatch.pyz").write_bytes(b"invalid")
        (self.root / "approval.json").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.stage()
        self.assertFalse(self.out.exists())

    def test_rejected_signature_produces_no_launcher_input(self):
        (self.guest / "dispatch.pyz").write_bytes(b"invalid")
        (self.root / "manifest.json.sig").write_bytes(b"invalid")
        with patch.object(ci.subprocess, "run", side_effect=[None, subprocess.CalledProcessError(1, "verify")]) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                self.stage(True)
            self.assertEqual([c.args[0][1] for c in run.call_args_list], ["preflight", "verify"])
        self.assertFalse(self.out.exists())

    def test_wrong_guest_and_wrong_fx(self):
        (self.guest / "dispatch.pyz").write_bytes(b"invalid")
        for key in ("payloadBaseURL", "fxGitCommit", "fxVersion", "fxBuild", "channel", "officialWMTRSHA256"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                (self.root / "feed.json").write_text(json.dumps({"component": dict(self.feed["component"], **{key: "wrong"})}))
                self.stage()
        (self.root / "feed.json").write_text(json.dumps(self.feed))
        (self.guest / "compatibility.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.stage()

    def test_only_public_inputs(self):
        (self.guest / "dispatch.pyz").write_bytes(b"invalid")
        (self.root / "extra").write_text("unexpected")
        with self.assertRaises(ValueError):
            self.stage()
        self.assertFalse(self.out.exists())
