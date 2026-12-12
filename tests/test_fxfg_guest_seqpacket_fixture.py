from pathlib import Path
"""Pure protocol fixtures. They do not exercise Linux socket identity."""
import socket
import struct
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_seqpacket import Receiver, Refused, _FRAME, _MAGIC, _SCM_PIDFD, _require_message_identity


@unittest.skipUnless(sys.platform == "linux", "uses Linux ancillary constants")
class Protocol(unittest.TestCase):
    def setUp(self):
        self.sock = Mock(family=socket.AF_UNIX)
        self.sock.getblocking.return_value = False
        self.sock.getsockopt.side_effect = (socket.SOCK_SEQPACKET, 1, 1, 1)
        self.peer = Mock()
        self.sock.accept.return_value = (self.peer, None)
        self.peer.getsockopt.side_effect = (struct.pack("=iII", 123, 1000, 1000), 1, 1)
        self.ancillary = [(socket.SOL_SOCKET, socket.SCM_CREDENTIALS, struct.pack("=iII", 123, 1000, 1000)),
                          (socket.SOL_SOCKET, _SCM_PIDFD, struct.pack("=i", 10))]
        self.alive = True
        self.poller = Mock()
        self.poller.poll.return_value = []
        for target, settings in (
            ("fxfg_guest_seqpacket.os.pidfd_open", dict(return_value=9)),
            ("fxfg_guest_seqpacket.os.close", {}),
            ("fxfg_guest_seqpacket._pidfd_alive_for", dict(return_value=True)),
            ("fxfg_guest_seqpacket.select.poll", dict(return_value=self.poller)),
        ):
            p = patch(target, **settings)
            p.start()
            self.addCleanup(p.stop)
        self.receiver = Receiver(self.sock, uid=1000, pid=123, incarnation=lambda: self.alive)
        self.addCleanup(self.receiver.close)

    def packet(self, *, seq=1, flags=0):
        self.peer.recvmsg.return_value = (_FRAME.pack(_MAGIC, seq, 72, 0, 1, 2, 3, 4), self.ancillary, flags, None)

    def test_exact_event_then_changed_incarnation(self):
        self.packet()
        self.assertEqual(self.receiver.receive().hwnd, 2)
        self.alive = False
        with self.assertRaises(Refused):
            self.receiver.receive()
        self.peer.close.assert_called_once()

    def test_read_again_waits_when_no_record(self):
        self.peer.recvmsg.side_effect = BlockingIOError
        self.assertIsNone(self.receiver.receive())

    def assert_poisoned(self):
        with self.assertRaises(Refused):
            self.receiver.receive()
        with self.assertRaises(Refused):
            self.receiver.receive()
        self.peer.close.assert_called_once()

    def test_wrong_kernel_peer(self):
        self.peer.getsockopt.side_effect = (struct.pack("=iII", 124, 1000, 1000), 1, 1)
        self.packet()
        self.assert_poisoned()

    def test_no_sequence_gap(self):
        self.packet(seq=2)
        self.assert_poisoned()

    def test_truncated_control_retires_epoch(self):
        self.packet(flags=socket.MSG_CTRUNC)
        self.assert_poisoned()

    def test_recheck_after_kernel_read(self):
        raw = _FRAME.pack(_MAGIC, 1, 73, 0, 1, 2, 3, 4)

        def replaced(*args):
            self.poller.poll.return_value = [(9, 1)]
            return raw, self.ancillary, 0, None

        self.peer.recvmsg.side_effect = replaced
        self.assert_poisoned()

    def test_connection_credential_cannot_substitute_for_message_credential(self):
        self.ancillary.pop(0)
        self.packet()
        self.assert_poisoned()

    def test_wrong_packet_sender_with_original_peer(self):
        self.ancillary[0] = (socket.SOL_SOCKET, socket.SCM_CREDENTIALS, struct.pack("=iII", 124, 1000, 1000))
        self.packet()
        self.assert_poisoned()

    def test_unexpected_fd_is_closed_on_refusal(self):
        self.ancillary.append((socket.SOL_SOCKET, socket.SCM_RIGHTS, struct.pack("=i", 11)))
        with patch("fxfg_guest_seqpacket.os.close") as close:
            with self.assertRaises(Refused):
                _require_message_identity(self.ancillary, 0, 123, 1000)
        self.assertEqual({c.args[0] for c in close.call_args_list}, {10, 11})
