"""Atomically expose the launcher-verified DXMT window companion pair.

Input trust comes from the App's signed inventory, not this module. Call only
inside the already-verified Guest session and before Steam dispatch. The caller
retrieves the pair only for its owned lifetime. No base Proton/game path is
read or changed here.
"""
from dataclasses import dataclass
import ctypes
import hashlib
import os
from pathlib import Path
import re
import stat

from fxfg_guest_seqpacket import Refused

_MAX = 16 * 1024 * 1024
_HASH = re.compile(r"[a-f0-9]{64}")
_PE_NAME = "fxfg_window_v1.dll"
_UNIX_NAME = "fxfg_window_v1.so"


@dataclass(frozen=True)
class VerifiedPairInput:
    pe: bytes
    unix: bytes
    pe_sha256: str
    unix_sha256: str


def _verify(data, expected):
    if (type(data) is not bytes or not 1 <= len(data) <= _MAX
            or type(expected) is not str or not _HASH.fullmatch(expected)
            or hashlib.sha256(data).hexdigest() != expected):
        raise Refused("companion bytes differ from signed inventory")


def _known_machine(pair):
    pe, elf = pair.pe, pair.unix
    if len(pe) < 64 or pe[:2] != b"MZ" or len(elf) < 64 or elf[:7] != b"\x7fELF\x02\x01\x01":
        return False
    header = int.from_bytes(pe[60:64], "little")
    return (64 <= header <= len(pe) - 6 and pe[header:header+6] == b"PE\0\0\x64\x86"
            and elf[16:20] == b"\x03\x00\x3e\x00")


def _write(parent, name, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(name, flags, 0o600, dir_fd=parent)
    info = os.fstat(fd)
    identity = (info.st_dev, info.st_ino)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
    except BaseException:
        _remove_known(parent, name, identity)
        raise
    return identity


def _publish(root, pending, final):
    """Linux RENAME_NOREPLACE; never downgrade to a replacing rename."""
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        rename = libc.renameat2
    except AttributeError as exc:
        raise Refused("atomic no-replace unavailable") from exc
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(root, os.fsencode(pending), root, os.fsencode(final), 1):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def _remove_known(parent, name, identity):
    try:
        got = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return
    if stat.S_ISREG(got.st_mode) and (got.st_dev, got.st_ino) == identity:
        os.unlink(name, dir_fd=parent)


@dataclass(frozen=True)
class PairLease:
    scope: Path
    scope_identity: tuple[int, int]
    tree_identity: tuple[int, int]
    files: tuple[tuple[str, tuple[int, int]], ...]

    def retire(self) -> None:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        root = os.open(self.scope, flags)
        try:
            scope = os.fstat(root)
            if (scope.st_dev, scope.st_ino) != self.scope_identity:
                raise Refused("session scope no longer owned")
            child = os.open("companion", flags, dir_fd=root)
            try:
                tree = os.fstat(child)
                if (tree.st_dev, tree.st_ino) != self.tree_identity or tree.st_uid != os.geteuid() or tree.st_mode & 0o077:
                    raise Refused("companion tree changed")
                if set(os.listdir(child)) != {name for name, _ in self.files}:
                    raise Refused("companion contents changed")
                for name, expected in self.files:
                    entry = os.stat(name, dir_fd=child, follow_symlinks=False)
                    if (not stat.S_ISREG(entry.st_mode) or entry.st_uid != os.geteuid()
                            or entry.st_nlink != 1 or (entry.st_dev, entry.st_ino) != expected):
                        raise Refused("companion file changed")
                for name, identity in self.files:
                    _remove_known(child, name, identity)
                os.fsync(child)
                current = os.stat("companion", dir_fd=root, follow_symlinks=False)
                if (current.st_dev, current.st_ino) != self.tree_identity:
                    raise Refused("companion scope changed during retirement")
                os.rmdir("companion", dir_fd=root)
                os.fsync(root)
            finally:
                os.close(child)
        finally:
            os.close(root)


def stage_pair(scope: Path, pair: VerifiedPairInput) -> PairLease:
    """Commit two verified binary bytes as one private tree or refuse.

    This unit does not assert payload ABI beyond coarse PE/ELF identity, prove
    Wine's selected drive mapping, start a broker or authorize loading. The
    selected tool and signed WineMetal pair must still be checked separately.
    """
    _verify(pair.pe, pair.pe_sha256)
    _verify(pair.unix, pair.unix_sha256)
    if not _known_machine(pair):
        raise Refused("unexpected PE/ELF companion architecture")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    root = os.open(scope, directory_flags)
    staging = None
    final = "companion"
    pending = ".companion-pending"
    written = {}
    try:
        info = os.fstat(root)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise Refused("unowned or shared session directory")
        if final in os.listdir(root):
            raise Refused("never overwrite an existing companion")
        os.mkdir(pending, 0o700, dir_fd=root)
        staging = os.open(pending, directory_flags, dir_fd=root)
        for name, data in ((_PE_NAME, pair.pe), (_UNIX_NAME, pair.unix)):
            written[name] = _write(staging, name, data)
        os.fsync(staging)
        tree = os.fstat(staging)
        lease = PairLease(scope, (info.st_dev, info.st_ino), (tree.st_dev, tree.st_ino), tuple(written.items()))
        _publish(root, pending, final)
        try:
            os.fsync(root)
        except OSError:
            # Dispatch has not received the lease. Retire only this exact pair.
            lease.retire()
            raise
        return lease
    except BaseException:
        if staging is not None:
            # Never remove from a potentially newly published directory.
            try:
                opened = os.fstat(staging)
                current = os.stat(pending, dir_fd=root, follow_symlinks=False)
                if (opened.st_dev, opened.st_ino) == (current.st_dev, current.st_ino):
                    for name, identity in written.items():
                        _remove_known(staging, name, identity)
                    try:
                        os.rmdir(pending, dir_fd=root)
                    except OSError:
                        pass
            except FileNotFoundError:
                pass
        raise
    finally:
        if staging is not None:
            os.close(staging)
        os.close(root)
