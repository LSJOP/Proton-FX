"""Receiver for the session-scoped FXFG graphics witness.

The caller owns the listening socket and must already know the game's process,
boot and loaded component identity. The peer supplies only window evidence;
its messages cannot select that identity, change FX settings or enable MetalFX.
"""
from dataclasses import dataclass
import os
import select
import socket
import struct
import sys
from typing import Callable, Optional

_FRAME = struct.Struct(">8sBBHIQQQ")
_PEER = struct.Struct("=iII")
_MAGIC = b"FXFGGW\x01\0"
# Linux v6.12 UAPI; older Python versions omit the names.
_PASS_PIDFD = getattr(socket, "SO_PASSPIDFD", 76)
_SCM_PIDFD = getattr(socket, "SCM_PIDFD", 4)
_FD = struct.Struct("=i")
_CONTROL_SIZE = socket.CMSG_SPACE(_PEER.size) + socket.CMSG_SPACE(_FD.size)


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class WindowEvent:
    sequence: int
    kind: int
    xid: int
    hwnd: int
    view: int
    layer: int


def prepare_listener(listener: socket.socket) -> None:
    """Call before listening; Windows/macOS and unsupported kernels refuse."""
    if (sys.platform != "linux" or listener.family != socket.AF_UNIX
            or listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_SEQPACKET
            or listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN)):
        raise Refused("listener not safely configurable")
    try:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        listener.setsockopt(socket.SOL_SOCKET, _PASS_PIDFD, 1)
    except OSError as exc:
        raise Refused("kernel does not support per-event process identity") from exc


def _pidfd_alive_for(fd: int, pid: int) -> bool:
    poll = select.poll()
    poll.register(fd, select.POLLIN)
    if poll.poll(0):
        return False
    with open(f"/proc/self/fdinfo/{fd}", "rb") as info:
        value = info.read(4097)
    rows = [row.split() for row in value.splitlines() if row.startswith(b"Pid:")]
    return len(value) <= 4096 and rows == [[b"Pid:", str(pid).encode("ascii")]] and not poll.poll(0)


def _require_message_identity(ancillary, flags: int, pid: int, uid: int) -> None:
    pending, pidfds, creds = set(), [], []
    bad = bool(flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
    try:
        for level, kind, value in ancillary:
            if level == socket.SOL_SOCKET and kind in (_SCM_PIDFD, socket.SCM_RIGHTS):
                full = len(value) // _FD.size * _FD.size
                handles = [fd for (fd,) in _FD.iter_unpack(value[:full])]
                pending.update(fd for fd in handles if fd >= 0)
                if kind != _SCM_PIDFD or len(value) != _FD.size or len(handles) != 1 or handles[0] < 0:
                    bad = True
                else:
                    pidfds.extend(handles)
            elif level == socket.SOL_SOCKET and kind == socket.SCM_CREDENTIALS and len(value) == _PEER.size:
                creds.append(_PEER.unpack(value)[:2])
            else:
                bad = True
        if bad or creds != [(pid, uid)] or len(pidfds) != 1 or not _pidfd_alive_for(pidfds[0], pid):
            raise Refused("missing or conflicting per-event process identity")
    finally:
        for fd in pending:
            os.close(fd)


class Receiver:
    """Consumes one bounded connection; a fault irrevocably ends the epoch."""

    def __init__(self, listener: socket.socket, *, pid: int, uid: int,
                 incarnation: Callable[[], bool]):
        if (type(pid) is not int or pid <= 1 or type(uid) is not int or uid <= 0
                or listener.family != socket.AF_UNIX
                or listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_SEQPACKET
                or listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) != 1
                or listener.getsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED) != 1
                or listener.getsockopt(socket.SOL_SOCKET, _PASS_PIDFD) != 1
                or listener.getblocking()):
            raise Refused("wrong listener or process")
        self._listener = listener
        self._pid = pid
        self._uid = uid
        self._incarnation = incarnation
        self._peer = None
        self._pidfd = -1
        self._sequence = 0
        try:
            if not incarnation():
                raise Refused("unverified process incarnation")
            self._pidfd = os.pidfd_open(pid)
            self._liveness = select.poll()
            self._liveness.register(self._pidfd, select.POLLIN)
            self._check()
        except BaseException:
            self.close()
            raise

    def _check(self) -> None:
        if self._pidfd < 0 or self._liveness.poll(0) or not self._incarnation():
            raise Refused("process incarnation lost")

    def receive(self) -> Optional[WindowEvent]:
        if self._pidfd < 0:
            raise Refused("epoch already retired")
        try:
            self._check()
            if self._peer is None:
                peer, _ = self._listener.accept()
                self._peer = peer
                peer.setblocking(False)
                pid, uid, _ = _PEER.unpack(peer.getsockopt(socket.SOL_SOCKET,
                                                           socket.SO_PEERCRED, _PEER.size))
                if pid != self._pid or uid != self._uid:
                    raise Refused("unexpected peer identity")
                if (peer.getsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED) != 1
                        or peer.getsockopt(socket.SOL_SOCKET, _PASS_PIDFD) != 1):
                    raise Refused("listener identity settings did not carry over")
                self._check()
            raw, control, flags, _ = self._peer.recvmsg(
                _FRAME.size, _CONTROL_SIZE, socket.MSG_DONTWAIT | socket.MSG_CMSG_CLOEXEC)
            _require_message_identity(control, flags, self._pid, self._uid)
            if len(raw) != _FRAME.size:
                raise Refused("invalid witness packet")
            magic, seq, kind, reserved, xid, hwnd, view, layer = _FRAME.unpack(raw)
            if (magic != _MAGIC or not 1 <= seq <= 64 or seq != self._sequence + 1
                    or kind not in (72, 73) or reserved or not xid
                    or not 0 < hwnd <= 0xffffffff or not view or not layer):
                raise Refused("invalid or noncontiguous window event")
            self._check()
            self._sequence = seq
            return WindowEvent(seq, kind, xid, hwnd, view, layer)
        except BlockingIOError:
            return None
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self._peer is not None:
            self._peer.close()
            self._peer = None
        if self._pidfd >= 0:
            os.close(self._pidfd)
            self._pidfd = -1
