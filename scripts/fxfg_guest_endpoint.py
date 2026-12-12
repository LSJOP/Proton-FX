"""One-launch owner of the FXFG Guest socket, not a daemon or CLI."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import socket
import stat

from fxfg_guest_seqpacket import Refused, prepare_listener

_TOKEN = re.compile(r"[0-9a-f]{32}")


def _private(path: Path, uid: int, kind) -> os.stat_result:
    found = path.lstat()
    if not kind(found.st_mode) or found.st_uid != uid or found.st_mode & 0o077:
        raise Refused("endpoint scope is not private")
    return found


def _same(path: Path, expected: os.stat_result, *, kind, uid: int) -> bool:
    try:
        got = _private(path, uid, kind)
    except (OSError, Refused):
        return False
    return (got.st_dev, got.st_ino) == (expected.st_dev, expected.st_ino)


def _public_root(uid: int) -> Path:
    for path in (Path("/run"), Path("/run/user")):
        got = path.lstat()
        if not stat.S_ISDIR(got.st_mode) or got.st_uid != 0 or got.st_mode & 0o022:
            raise Refused("unexpected OS runtime directory")
    return Path("/run/user") / str(uid)


@contextmanager
def _owned_endpoint(runtime: Path, uid: int, token: str, factory, prepare):
    if uid <= 0 or type(token) is not str or not _TOKEN.fullmatch(token):
        raise Refused("uncanonical session")
    _private(runtime, uid, stat.S_ISDIR)
    scope = runtime / ("fxfg-window-v1." + token)
    wire = scope / "wire.sock"
    if len(os.fsencode(wire)) >= 108:
        raise Refused("address won't fit in sockaddr_un")
    # Atomic, exclusive: never adopt, replace or recursively clean a stale path.
    scope.mkdir(mode=0o700)
    owner = _private(scope, uid, stat.S_ISDIR)
    node = None
    try:
        with factory(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.setblocking(False)
            prepare(listener)
            listener.bind(str(wire))
            initial = wire.lstat()
            if not stat.S_ISSOCK(initial.st_mode) or initial.st_uid != uid:
                raise Refused("bound object is not owned socket")
            if not _same(scope, owner, kind=stat.S_ISDIR, uid=uid):
                raise Refused("scope moved while binding")
            wire.chmod(0o600, follow_symlinks=False)
            node = _private(wire, uid, stat.S_ISSOCK)
            if (node.st_dev, node.st_ino) != (initial.st_dev, initial.st_ino):
                node = None
                raise Refused("endpoint changed after bind")
            listener.listen(1)
            yield listener, scope
    finally:
        if _same(scope, owner, kind=stat.S_ISDIR, uid=uid):
            if node is not None and _same(wire, node, kind=stat.S_ISSOCK, uid=uid):
                wire.unlink()
            # rmdir only; unknown entries survive for inspection.
            try:
                scope.rmdir()
            except OSError:
                pass


def launch_endpoint(token: str):
    """Called by the authenticated one-launch broker before Steam dispatch.

    The broker retains the context for its owned FX lifetime; it stores no
    credential or persistent service. The receiver still requires independently
    verified process, boot and component evidence when the game appears.
    """
    uid = os.geteuid()
    return _owned_endpoint(_public_root(uid), uid, token, socket.socket, prepare_listener)
