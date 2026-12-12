import array
import multiprocessing as mp
import os
import socket
import tempfile
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_seqpacket import Receiver, Refused, _FRAME, _MAGIC, prepare_listener


def payload(seq):
    return _FRAME.pack(_MAGIC, seq, 72, 0, 1, 2, 3, 4)


def sender(path, pipe, behavior):
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as sock:
        pipe.recv()
        sock.connect(path)
        if behavior == "ancillary":
            sock.sendmsg([payload(1)], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [pipe.fileno()]))])
        elif behavior == "oversized":
            sock.send(payload(1) + b"x")
        elif behavior == "sequence":
            sock.send(payload(2))
        elif behavior == "good":
            sock.send(payload(1))
        pipe.send(True)
        pipe.recv()


@unittest.skipUnless(sys.platform == "linux" and os.environ.get("FXFG_REAL_GUEST_SOCKET_TEST") == "1",
                     "requires the explicit Linux Guest integration test")
class Tests(unittest.TestCase):
    def scenario(self, behavior, *, wrong_pid=False):
        with tempfile.TemporaryDirectory() as root, socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            path = str(Path(root, "wire.sock"))
            listener.bind(path)
            prepare_listener(listener)
            listener.listen(1)
            listener.setblocking(False)
            local, remote = mp.Pipe()
            child = mp.Process(target=sender, args=(path, remote, behavior))
            child.start()
            remote.close()
            self.addCleanup(child.close)
            try:
                accepted = True
                receiver = Receiver(listener, pid=os.getpid() if wrong_pid else child.pid,
                                    uid=os.getuid(), incarnation=lambda: accepted)
                try:
                    self.assertIsNone(receiver.receive())
                    local.send(True)
                    self.assertTrue(local.poll(3))
                    local.recv()
                    if behavior == "good" and not wrong_pid:
                        event = receiver.receive()
                        self.assertEqual((event.kind, event.sequence, event.hwnd), (72, 1, 2))
                        self.assertIsNone(receiver.receive())
                        accepted = False
                    with self.assertRaises(Refused):
                        receiver.receive()
                    with self.assertRaises(Refused):
                        receiver.receive()
                finally:
                    receiver.close()
                    local.send(True)
            finally:
                local.close()
                child.join(3)
                if child.is_alive():
                    child.terminate()
                    child.join()
                self.assertEqual(child.exitcode, 0)

    def test_good_then_revoked(self): self.scenario("good")
    def test_wrong_pid(self): self.scenario("good", wrong_pid=True)
    def test_truncated(self): self.scenario("oversized")
    def test_out_of_order(self): self.scenario("sequence")
    def test_unexpected_ancillary(self): self.scenario("ancillary")


if __name__ == "__main__":
    unittest.main()
