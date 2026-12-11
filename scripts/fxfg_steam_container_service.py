"""Find the existing official Proton service for the exact running container.

Valve documents com.steampowered.App<appid> for the per-title Steam Runtime
launcher service. This module only reads D-Bus daemon ownership metadata.
It never activates a missing service, enters namespaces, or launches a binary.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat
import subprocess

from fxfg_guest_focus import APP_ID, FocusedGame, _GAME_SCOPE, _process
from fxfg_wineserver_identity import _namespaces

_ACTOR = re.compile(r"steam-runtime-launcher-service|(?:aarch64-linux-gnu-|x86_64-linux-gnu-)?srt-launcher-service")
_OWNER = re.compile(r":[0-9]+\.[0-9]+")


class ServiceRefused(ValueError):
    pass


@dataclass(frozen=True)
class Service:
    owner: str
    pid: int
    start: int


def bind_owner(uid, game_namespaces, *, lookup_owner, lookup_pid, process):
    owner = lookup_owner()
    if not isinstance(owner, str) or not _OWNER.fullmatch(owner):
        raise ServiceRefused("missing per-title bus owner")
    pid = lookup_pid(owner)
    if type(pid) is not int or pid < 2:
        raise ServiceRefused("missing launcher service process")
    first = process(pid)
    started, owner_uid, namespaces, binary = first
    if (type(started) is not int or started <= 0 or owner_uid != uid or namespaces != game_namespaces
            or not isinstance(binary, str) or not _ACTOR.fullmatch(binary)):
        raise ServiceRefused("launcher service is not in the game's container")
    if lookup_owner() != owner or lookup_pid(owner) != pid or process(pid) != first:
        raise ServiceRefused("launcher service changed during observation")
    return Service(owner, pid, started)


def bind_unique_owner(uid, game_namespaces, scope, *, list_owners, lookup_pid, process, scope_of):
    """Only an existing unique name whose actor shares the exact Steam scope."""
    if not isinstance(scope, str) or not _GAME_SCOPE.fullmatch(scope.rsplit("/", 1)[-1]):
        raise ServiceRefused("Exact Steam app scope required")

    def candidate():
        rows = list_owners()
        if not isinstance(rows, str) or len(rows) > 65536 or rows.count("\n") > 512:
            raise ServiceRefused("User bus metadata unavailable or too large")
        matches = []
        for row in rows.splitlines():
            fields = row.split(maxsplit=2)
            if (len(fields) < 2 or not _OWNER.fullmatch(fields[0])
                    or not re.fullmatch(r"[0-9]{1,10}", fields[1])):
                continue
            owner, pid = fields[0], int(fields[1])
            if pid < 2:
                continue
            try:
                level = scope_of(pid)
                if level != scope:
                    continue
                born, account, ns, executable = process(pid)
            except (OSError, ServiceRefused):
                # A disappeared process cannot match a second live bracket.
                continue
            if account == uid and ns == game_namespaces and _ACTOR.fullmatch(executable):
                if type(born) is int and born > 0:
                    matches.append(Service(owner, pid, born))
        if len(matches) != 1:
            raise ServiceRefused("No unique existing Steam launch connection in exact game scope")
        return matches[0]

    first = candidate()
    if lookup_pid(first.owner) != first.pid or candidate() != first or lookup_pid(first.owner) != first.pid:
        raise ServiceRefused("Launcher connection changed during unique-name proof")
    return first


def _scope(pid):
    rows = (Path("/proc") / str(pid) / "cgroup").read_text().splitlines()
    scopes = [row[3:] for row in rows if row.startswith("0::")]
    return scopes[0] if len(scopes) == 1 else None


def _metadata(pid):
    root = Path("/proc") / str(pid)
    fields = (root / "stat").read_text().rpartition(") ")[2].split()
    if len(fields) < 20 or fields[0] in {"X", "Z", "x"}:
        raise ServiceRefused("launcher service is not live")
    return (int(fields[19]), root.stat().st_uid, _namespaces(root),
            Path(os.readlink(root / "exe")).name)


def read_game_service(focus):
    if not isinstance(focus, FocusedGame):
        raise ServiceRefused("Game process unverified")
    process_epoch = _process(focus.linux_pid)
    if process_epoch[0] != focus.linux_start:
        raise ServiceRefused("Game process epoch changed")
    uid = os.getuid()
    socket = Path(f"/run/user/{uid}/bus")
    st = socket.lstat()
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != uid:
        raise ServiceRefused("local user bus is unavailable")
    game = Path("/proc") / str(focus.linux_pid)
    namespaces = _namespaces(game)

    def busctl(*args):
        return subprocess.run(["/usr/bin/busctl", f"--address=unix:path={socket}",
                               "--no-pager", "--timeout=500ms", *args],
                              check=True, text=True, timeout=.75, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL).stdout.strip()

    def call(method, value):
        return busctl("call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                      "org.freedesktop.DBus", method, "s", value)

    def lookup_owner():
        reply = call("GetNameOwner", f"com.steampowered.App{APP_ID}")
        owner = re.fullmatch(r's "(:[0-9]+\.[0-9]+)"', reply)
        return owner.group(1) if owner else None

    def lookup_pid(owner):
        reply = re.fullmatch(r"u ([0-9]+)", call("GetConnectionUnixProcessID", owner))
        return int(reply.group(1)) if reply else None

    try:
        name = f"com.steampowered.App{APP_ID}"
        presence = call("NameHasOwner", name)
        if presence == "b true":
            service = bind_owner(uid, namespaces, lookup_owner=lookup_owner,
                                 lookup_pid=lookup_pid, process=_metadata)
        elif presence == "b false":
            service = bind_unique_owner(uid, namespaces, process_epoch[1],
                                        list_owners=lambda: busctl("--unique", "--no-legend", "list"),
                                        lookup_pid=lookup_pid, process=_metadata, scope_of=_scope)
            if call("NameHasOwner", name) != "b false":
                raise ServiceRefused("Per-title owner appeared during unique-name proof")
        else:
            raise ServiceRefused("Malformed D-Bus ownership response")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise ServiceRefused("No verified per-title Steam Runtime service") from error
    if _process(focus.linux_pid) != process_epoch or _namespaces(game) != namespaces:
        raise ServiceRefused("Game process epoch changed")
    return service
