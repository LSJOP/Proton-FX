"""Private Linux DEV receiver, not a public CLI or launch adapter.

The owned runner creates and keeps the AF_UNIX datagram endpoint in the exact
Guest/account/namespace. Message bytes carry no process authority. Refusal must
invalidate that worker epoch. No password, raw pointer or socket path is logged.
"""
from pathlib import Path
import os
import select
import socket
import struct
import sys

from fxfg_wmtr_binding import GuestProcess, PrivateGuestWire, WorkerIncarnation


# Linux UAPI v6.12 (asm-generic/socket.h and include/linux/socket.h).
# Some supported Python builds do not yet expose these constants.
_PASS_PIDFD = getattr(socket, "SO_PASSPIDFD", 76)
_SCM_PIDFD = getattr(socket, "SCM_PIDFD", 4)
_WORD = struct.Struct("=i")
_CRED = struct.Struct("=iII")
_FRAME = struct.Struct(">8sBBHIQQQ")
_MAGIC = b"FXFGGW\x01\0"


class GuestWireRefused(ValueError):
    pass


def prepare_receiver(sock):
    if sys.platform != "linux" or sock.family != socket.AF_UNIX or sock.type != socket.SOCK_DGRAM:
        raise GuestWireRefused("requires the private Linux datagram endpoint")
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        sock.setsockopt(socket.SOL_SOCKET, _PASS_PIDFD, 1)
    except OSError as exc:
        raise GuestWireRefused("kernel sender pidfd unavailable") from exc


def _read_words(data):
    if len(data) != _FRAME.size:
        raise GuestWireRefused("invalid bounded packet size")
    magic, sequence, call, reserved, xid, hwnd, view, layer = _FRAME.unpack(data)
    if (magic != _MAGIC or not 1 <= sequence <= 64 or call not in (72, 73) or reserved
            or not xid or not 0 < hwnd < 2**32 or not view or not layer):
        raise GuestWireRefused("invalid lifetime packet")
    return sequence, call, xid, hwnd, view, layer


def _live_pidfd(fd, pid):
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    if poller.poll(0):
        return False
    with (Path("/proc/self/fdinfo") / str(fd)).open("rb") as file:
        info = file.read(4097)
    if len(info) > 4096:
        return False
    pids = [word.split() for word in info.splitlines() if word.startswith(b"Pid:")]
    return pids == [[b"Pid:", str(pid).encode("ascii")]] and not poller.poll(0)


def receive_wire(sock, *, worker, process, uid, current_process):
    """Read at most one authenticated datagram, or return None for no data.

    The runner's `current_process(pid)` must itself verify the intended
    boot/start, Steam scope and loaded DEV probe, and return a GuestProcess.
    Never downgrade to bare PID on kernels with no SCM_PIDFD. Reverify after
    consuming so a dead/reused PID cannot convert a queued packet into proof.
    """
    if (sys.platform != "linux" or type(worker) is not WorkerIncarnation or not worker.valid()
            or type(process) is not GuestProcess or not process.valid()
            or type(uid) is not int or uid <= 0
            or sock.family != socket.AF_UNIX or sock.type != socket.SOCK_DGRAM
            or sock.getsockopt(socket.SOL_SOCKET, _PASS_PIDFD) != 1
            or sock.getsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED) != 1):
        raise GuestWireRefused("unknown sender scope")
    try:
        data, ancillary, flags, _ = sock.recvmsg(
            _FRAME.size, socket.CMSG_SPACE(_CRED.size) + socket.CMSG_SPACE(_WORD.size),
            socket.MSG_DONTWAIT | socket.MSG_CMSG_CLOEXEC)
    except BlockingIOError:
        return None
    handles, pidfds, creds = [], [], []
    unrecognized = False
    try:
        for level, kind, value in ancillary:
            if level == socket.SOL_SOCKET and kind in (_SCM_PIDFD, socket.SCM_RIGHTS):
                # SCM_RIGHTS is impermissible. Still close any installed fds,
                # including fd(s) included before an ancillary truncation.
                fds = [word[0] for word in _WORD.iter_unpack(value[:len(value) // _WORD.size * _WORD.size])]
                handles.extend(fds)
                if kind == _SCM_PIDFD and len(value) == _WORD.size:
                    pidfds.extend(fds)
                else:
                    unrecognized = True
            elif level == socket.SOL_SOCKET and kind == socket.SCM_CREDENTIALS and len(value) == _CRED.size:
                creds.append(_CRED.unpack(value))
            else:
                unrecognized = True
        if (unrecognized or flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC)
                or len(pidfds) != 1 or len(creds) != 1
                or creds[0][:2] != (process.pid, uid)
                or not _live_pidfd(pidfds[0], process.pid)
                or current_process(process.pid) != process
                or not _live_pidfd(pidfds[0], process.pid)):
            raise GuestWireRefused("packet lacks the exact live kernel sender")
        return PrivateGuestWire(worker, process, *_read_words(data))
    finally:
        for fd in handles:
            os.close(fd)
