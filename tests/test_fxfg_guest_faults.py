"""Isolated Guest failure boundaries. Only Linux exercises renameat2 itself."""
from contextlib import contextmanager
import errno
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from test_fxfg_guest_runtime_pair import fixture
import fxfg_guest_runtime_pair as pair
import fxfg_guest_launch as launch


class GuestFaults(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.payload = fixture()
        if sys.platform != "linux":
            # Single writer, fresh temp directory. Never used by the runtime.
            def publish(fd, source, target):
                self.assertNotIn(target, os.listdir(fd))
                os.rename(source, target, src_dir_fd=fd, dst_dir_fd=fd)
            swap = patch.object(pair, "_publish", publish)
            swap.start()
            self.addCleanup(swap.stop)

    def test_storage_full(self):
        for phase in ("first", "second", "directory", "published"):
            with self.subTest(phase=phase):
                sync = os.fsync
                calls = iter(("first", "second", "directory", "published"))

                def fault(fd):
                    if next(calls, None) == phase:
                        raise OSError(errno.ENOSPC, "full")
                    sync(fd)

                with patch.object(os, "fsync", fault), self.assertRaises(OSError) as failure:
                    pair.stage_pair(self.root, self.payload)
                self.assertEqual(failure.exception.errno, errno.ENOSPC)
                self.assertEqual(list(self.root.iterdir()), [])
                pair.stage_pair(self.root, self.payload).retire()

    def test_disconnect_before_dispatch(self):
        @contextmanager
        def endpoint(token):
            yield Mock(), self.root

        for error in (ConnectionResetError(), BrokenPipeError()):
            with patch.object(launch, "launch_endpoint", endpoint), self.assertRaises(type(error)):
                with launch.prepare_launch("bound", Mock(side_effect=["bound", error]), self.payload):
                    self.fail("dispatched on lost binding")
            self.assertEqual(list(self.root.iterdir()), [])

    def test_competing_session_cannot_replace_pair(self):
        lease = pair.stage_pair(self.root, self.payload)
        with self.assertRaises(pair.Refused):
            pair.stage_pair(self.root, self.payload)
        lease.retire()
