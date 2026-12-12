"""Filesystem-only owner tests; kernel IPC belongs in the real Guest suite."""
from pathlib import Path
import os
import socket
import tempfile
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_endpoint import Refused, _owned_endpoint

_TOKEN = "0123456789abcdef0123456789abcdef"


class TestEndpoint(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fw-", dir="/tmp")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scope = self.root / ("fxfg-window-v1." + _TOKEN)
        self.factory = Mock(side_effect=RuntimeError("controlled pre-listen stop"))

    def endpoint(self, token=_TOKEN):
        return _owned_endpoint(self.root, os.getuid(), token, self.factory, Mock())

    def test_generated_scope_private_and_cleaned_when_open_fails(self):
        def failed(*args):
            self.assertEqual(args, (socket.AF_UNIX, socket.SOCK_SEQPACKET))
            self.assertEqual(self.scope.stat().st_mode & 0o777, 0o700)
            raise RuntimeError("controlled pre-listen stop")
        self.factory.side_effect = failed
        with self.assertRaisesRegex(RuntimeError, "controlled pre-listen stop"):
            with self.endpoint():
                self.fail("should not start")
        self.assertFalse(self.scope.exists())

    def test_stale_existing_scope_and_marker_remain(self):
        self.scope.mkdir()
        marker = self.scope / "owner"
        marker.write_text("keep")
        with self.assertRaises(FileExistsError):
            with self.endpoint():
                pass
        self.assertEqual(marker.read_text(), "keep")
        self.factory.assert_not_called()

    def test_symlink_scope_not_adopted(self):
        target = self.root / "target"
        target.mkdir()
        self.scope.symlink_to(target, target_is_directory=True)
        with self.assertRaises(FileExistsError):
            with self.endpoint():
                pass
        self.assertTrue(target.exists())
        self.assertTrue(self.scope.is_symlink())
        self.factory.assert_not_called()

    def test_world_accessible_scope_root_refused(self):
        self.root.chmod(0o755)
        with self.assertRaises(Refused):
            with self.endpoint():
                pass
        self.factory.assert_not_called()

    def test_noncanonical_token_refused(self):
        for token in ("A"*32, "../other", _TOKEN + "x"):
            with self.assertRaises(Refused):
                with self.endpoint(token):
                    pass
        self.factory.assert_not_called()
