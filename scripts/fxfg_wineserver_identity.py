"""Identify the already-running Wine server for an authorized FXFG focus read.

Uses the pinned Thin JE Wine prefix-device/inode socket convention. It does
not start Wine, write to the prefix, connect to its socket, attach a debugger
or examine game memory. Run on the same authenticated Guest as the focus read.
"""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

from fxfg_guest_focus import APP_ID, FocusRefused, FocusedGame, _process, read_scoped_focus


def select_listener(table, owned_inodes, expected_path):
    found = []
    for line in table.splitlines():
        row = line.split(maxsplit=7)
        if (len(row) != 8 or row[3:6] != ["00010000", "0001", "01"]
                or not row[6].isascii() or not row[6].isdecimal()
                or row[7] not in ("socket", expected_path)):
            continue
        inode = int(row[6])
        if inode > 0 and inode in owned_inodes:
            found.append(inode)
    return found[0] if len(found) == 1 else None


def _bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise FocusRefused("scoped metadata exceeded limit")
    return data


def _prefix(game):
    data = _bounded(game / "environ", 262144)
    values = [os.fsdecode(item[len(b"WINEPREFIX="):]) for item in data.split(b"\0")
              if item.startswith(b"WINEPREFIX=")]
    if len(values) != 1:
        raise FocusRefused("Wine prefix unknown")
    path = PurePosixPath(values[0])
    if not path.is_absolute() or ".." in path.parts or path == PurePosixPath("/"):
        raise FocusRefused("Wine prefix is not a scoped path")
    info = (game / "root" / str(path).lstrip("/")).stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise FocusRefused("Wine prefix unavailable")
    return info.st_dev, info.st_ino


def _namespaces(process):
    return tuple(os.readlink(process / "ns" / space) for space in ("mnt", "net", "user"))


def is_wine_server_command(comm, command):
    names = {"wineserver", "wineserver64"}
    if comm in names:
        return True
    if comm not in ("FEXInterpreter", "FEXLoader", "FEXServer", "exe"):
        return False
    try:
        return any(arg.startswith("/") and PurePosixPath(arg).name in names
                   for arg in command.decode("utf-8").split("\0")[:8])
    except UnicodeError:
        return False


def _start(process):
    line = _bounded(process / "stat", 4096).decode("ascii")
    head, sep, tail = line.rpartition(") ")
    cols = tail.split()
    if (not sep or not head.startswith(process.name + " (")
            or len(cols) < 20 or cols[0] in ("Z", "X", "x")):
        raise FocusRefused("not a live Wine server")
    comm = head[len(process.name) + 2:]
    if not is_wine_server_command(comm, b"") and not is_wine_server_command(
            comm, _bounded(process / "cmdline", 16384)):
        raise FocusRefused("not the Wine server runtime")
    return int(cols[19])


def _server_candidate(proc, namespaces, expected_dir):
    if proc.stat().st_uid != os.getuid() or _namespaces(proc) != namespaces:
        return None
    start = _start(proc)
    if os.readlink(proc / "cwd") != str(expected_dir):
        return None
    socket_path = expected_dir / "socket"
    socket = (proc / "root" / str(socket_path).lstrip("/")).lstat()
    if not stat.S_ISSOCK(socket.st_mode) or socket.st_uid != os.getuid() or socket.st_mode & 0o077:
        return None
    descriptors = set()
    for fd in (proc / "fd").iterdir():
        try:
            name = os.readlink(fd)
        except FileNotFoundError:
            continue
        match = re.fullmatch(r"socket:\[([0-9]+)\]", name)
        if match:
            descriptors.add(int(match.group(1)))
    table = _bounded(proc / "net" / "unix", 1048576).decode("utf-8", errors="replace")
    inode = select_listener(table, descriptors, str(socket_path))
    if inode is not None and _start(proc) == start:
        return (int(proc.name), start, inode, socket.st_dev, socket.st_ino)
    return None


def verify_wine_server(focus):
    if not isinstance(focus, FocusedGame):
        raise FocusRefused("Game focus must be read first")
    proc_root, cgroup_root = Path("/proc"), Path("/sys/fs/cgroup")
    game = proc_root / str(focus.linux_pid)
    before = _process(focus.linux_pid)
    if before[0] != focus.linux_start or before[2] not in (":1", ":1.0"):
        raise FocusRefused("Game process changed")
    cgroup = PurePosixPath(before[1])
    if (not cgroup.is_absolute() or ".." in cgroup.parts
            or not any(re.fullmatch(r"app-steam-app553850-[0-9]+\.scope", item) for item in cgroup.parts)):
        raise FocusRefused("Wrong Steam scope")
    namespaces = _namespaces(game)
    prefix = _prefix(game)
    server_dir = Path(f"/tmp/.wine-{os.getuid()}/server-{prefix[0]:x}-{prefix[1]:x}")
    listing = _bounded(cgroup_root / str(cgroup).lstrip("/") / "cgroup.procs", 16384).decode("ascii")
    pids = {int(row) for row in listing.splitlines() if row.isdecimal()}
    if focus.linux_pid not in pids or len(pids) > 256:
        raise FocusRefused("Process epoch not in the Steam scope")
    # The Steam scope verifies the game, not necessarily its long-lived Wine
    # server. Other same-uid processes are only considered if they own the
    # exact expected pinned prefix's server directory in the same namespaces.
    # Check cwd first so unrelated process command lines are never read.
    listeners = []
    rows = [row for row in proc_root.iterdir() if row.name.isdecimal()]
    if len(rows) > 2048:
        raise FocusRefused("Guest process table exceeded bound")
    for proc in rows:
        if proc.name == game.name:
            continue
        try:
            if proc.stat().st_uid != os.getuid() or os.readlink(proc / "cwd") != str(server_dir):
                continue
            if result := _server_candidate(proc, namespaces, server_dir):
                listeners.append(result)
        except (OSError, ValueError):
            continue
    if (len(listeners) != 1 or _process(focus.linux_pid) != before
            or _namespaces(game) != namespaces or _prefix(game) != prefix):
        raise FocusRefused("Exact existing Wine server could not be verified")
    return sha256(json.dumps((focus.boot, namespaces, prefix, listeners[0]),
                             separators=(",", ":")).encode()).hexdigest()


def main():
    try:
        focus = read_scoped_focus()
        server = verify_wine_server(focus)
        if read_scoped_focus() != focus:
            raise FocusRefused("focus changed during Wine server verification")
    except (OSError, ValueError, subprocess.SubprocessError):
        return 2
    print(json.dumps({"schema": 1, "appid": APP_ID, **asdict(focus), "wine_server": server},
                     separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
