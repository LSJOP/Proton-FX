#!/usr/bin/env python3
"""Exercises public fixture material only; never scans or writes a real disk."""
import errno
import fcntl
import os
from pathlib import Path
import pty
import select
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fxfg_key_custody as c

FIXTURE_SEED = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
FIXTURE_PUBLIC = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
FIXTURE_PASSWORD = b"a-test-only-key-password-not-for-real-use"


class CustodyTests(unittest.TestCase):
    def test_ciphertext_attachment_guard(self):
        with c.attachment_stage() as (directory, fd):
            self.assertEqual(directory.parent, Path("/private/tmp"))
            self.assertEqual(Path(directory).stat().st_mode & 0o777, 0o700)
        try:
            with c.attachment_stage(directory) as (_, fd):
                self.assertEqual(os.fstat(fd).st_ino, directory.stat().st_ino)
            directory.chmod(0o755)
            with self.assertRaises(c.Refused):
                with c.attachment_stage(directory):
                    self.fail("unsafe attachment staging permission accepted")
            with self.assertRaises(c.Refused):
                with c.attachment_stage(Path("/private/tmp")):
                    self.fail("root itself accepted")
        finally:
            directory.rmdir()

    def test_only_anonymous_pipe(self):
        r, w = os.pipe()
        try:
            self.assertTrue(c.anonymous_pipe(w))
        finally:
            os.close(r)
            os.close(w)
        with tempfile.TemporaryDirectory() as temp:
            fifo = Path(temp) / "named"
            os.mkfifo(fifo)
            fd = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
            try:
                self.assertFalse(c.anonymous_pipe(fd))
            finally:
                os.close(fd)

    def test_media_and_path_guards(self):
        with patch.object(c, "diskutil") as disk:
            with self.assertRaises(c.Refused):
                c.media_identity(Path.home())
            disk.assert_not_called()
        good = {"Internal": False, "OSInternalMedia": False, "VirtualOrPhysical": "Physical"}
        self.assertTrue(c.physical_store(good, good))
        for invalid in ({"Internal": True}, {"OSInternalMedia": True}, {"VirtualOrPhysical": "Virtual"}):
            self.assertFalse(c.physical_store(good, {**good, **invalid}))
        self.assertFalse(c.physical_store(good, {}))

    def test_private_backup_exclusivity(self):
        envelope = b"-----BEGIN ENCRYPTED PRIVATE KEY-----\nYWJjZA==\n-----END ENCRYPTED PRIVATE KEY-----\n"
        with tempfile.TemporaryDirectory() as temp:
            fd = os.open(temp, os.O_RDONLY | os.O_DIRECTORY)
            try:
                c.persist_backup(fd, envelope)
                self.assertEqual(c.read_backup(fd), envelope)
                with self.assertRaises(FileExistsError):
                    c.persist_backup(fd, envelope)
                target = Path(temp) / c.FILENAME
                target.chmod(0o644)
                with self.assertRaises(c.Refused):
                    c.read_backup(fd)
                target.unlink()
                target.symlink_to(Path(temp) / "never-open")
                with self.assertRaises(OSError):
                    c.read_backup(fd)
            finally:
                os.close(fd)

    def test_wrong_expected_public_refuses_export(self):
        encrypted = b"-----BEGIN ENCRYPTED PRIVATE KEY-----\nYWJjZA==\n-----END ENCRYPTED PRIVATE KEY-----\n"
        with patch.object(c, "read_passphrase", return_value=FIXTURE_PASSWORD), \
             patch.object(c, "password_tool", return_value=c.PRIVATE_PREFIX + FIXTURE_SEED), \
             patch.object(c, "public_from_der", return_value=FIXTURE_PUBLIC):
            with self.assertRaises(c.Refused):
                c.recover(encrypted, "0" * 64)

    def test_actual_crypto_terminal_roundtrip(self):
        c.check_openssl()
        child, fd = pty.fork()
        if child == 0:
            try:
                der = c.PRIVATE_PREFIX + FIXTURE_SEED
                with tempfile.TemporaryDirectory() as temp:
                    directory = os.open(temp, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        tool = c.password_tool

                        def use_fixture(*args, **kwargs):
                            if args[0] == "genpkey":
                                return der
                            return tool(*args, **kwargs)

                        with patch.object(c, "password_tool", use_fixture):
                            public, digest = c.create(directory)
                        if public != FIXTURE_PUBLIC or digest != c.sha(c.read_backup(directory)):
                            os._exit(1)
                    finally:
                        os.close(directory)
                os._exit(0)
            except BaseException:
                os._exit(1)
        try:
            fcntl.fcntl(fd, fcntl.F_SETFL, os.O_NONBLOCK)
            observed = b""
            responses = 0
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if not select.select([fd], [], [], 0.1)[0]:
                    continue
                try:
                    block = os.read(fd, 4096)
                except OSError as exc:
                    if exc.errno == errno.EIO:  # EOF on a PTY after child exits
                        break
                    raise
                if not block:
                    break
                observed += block
                while responses < observed.lower().count(b"passphrase"):
                    os.write(fd, FIXTURE_PASSWORD + b"\n")
                    responses += 1
            else:
                self.fail("interactive fixture timed out; no terminal data printed")
            _, status = os.waitpid(child, 0)
            child = 0
            self.assertEqual(os.waitstatus_to_exitcode(status), 0)
            self.assertEqual(responses, 3)
            self.assertFalse(FIXTURE_PASSWORD in observed, "password was echoed")
            self.assertFalse(FIXTURE_SEED.hex().encode() in observed, "private fixture bytes were printed")
        finally:
            if child:
                try:
                    os.kill(child, 9)
                    os.waitpid(child, 0)
                except ProcessLookupError:
                    pass
            os.close(fd)


if __name__ == "__main__":
    unittest.main()
