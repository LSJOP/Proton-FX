from pathlib import Path
import os
import socket
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_wire import GuestWireRefused, _read_words, prepare_receiver, receive_wire
from fxfg_wmtr_binding import GuestProcess, WorkerIncarnation


MAGIC = b"FXFGGW\x01\0"
FIXTURE = struct.pack(">8sBBHIQQQ", MAGIC, 1, 72, 0, 31, 7, 89, 101)
WORKER = WorkerIncarnation(423, "a7310880-be4e-4f7e-97b4-a67849d16bc2")
PROCESS = GuestProcess("0a737198-0337-4a36-9a9a-5a1b692b16a7", os.getpid(), 7449)


class GuestWireTests(unittest.TestCase):
    def test_fixed_wire_format_accepts_only_creation_or_release(self):
        self.assertEqual(_read_words(FIXTURE), (1, 72, 31, 7, 89, 101))
        self.assertEqual(_read_words(FIXTURE[:9] + bytes((73,)) + FIXTURE[10:])[1], 73)
        for data in (b"", FIXTURE[:-1], FIXTURE + b"0", FIXTURE[:9] + b"\0" + FIXTURE[10:],
                     b"0" + FIXTURE[1:], FIXTURE[:8] + b"\0" + FIXTURE[9:],
                     FIXTURE[:11] + b"\x01" + FIXTURE[12:], FIXTURE[:12] + b"\0"*4 + FIXTURE[16:]):
            self.assertRaises(GuestWireRefused, _read_words, data)

    @unittest.skipUnless(sys.platform == "linux" and os.getuid() > 0, "needs unprivileged Linux kernel credentials")
    def test_credentials_and_pidfd_are_for_the_actual_living_sender(self):
        runtime, owner = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
        with runtime, owner:
            try:
                prepare_receiver(owner)
            except GuestWireRefused:
                self.skipTest("this Linux kernel does not provide SCM_PIDFD")
            uid = os.getuid()
            current = lambda pid: PROCESS if pid == PROCESS.pid else None
            read = lambda: receive_wire(owner, worker=WORKER, process=PROCESS, uid=uid,
                                        current_process=current)
            self.assertIsNone(read())
            runtime.send(FIXTURE)
            self.assertEqual(read().xid, 31)
            runtime.send(FIXTURE)
            with self.assertRaises(GuestWireRefused):
                receive_wire(owner, worker=WORKER, process=PROCESS, uid=uid + 1,
                             current_process=current)
            runtime.send(FIXTURE)
            with self.assertRaises(GuestWireRefused):
                receive_wire(owner, worker=WORKER, process=PROCESS, uid=uid,
                             current_process=lambda pid: None)
            runtime.send(FIXTURE + b"x" * 64)
            self.assertRaises(GuestWireRefused, read)


if __name__ == "__main__":
    unittest.main()
