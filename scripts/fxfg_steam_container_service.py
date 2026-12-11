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

from fxfg_guest_focus import APP_ID, FocusedGame, _process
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


def _metadata(pid):
    root = Path("/proc") / str(pid)
    fields = (root / "stat").read_text().rpartition(") ")[2].split()
    if len(fields) < 20 or fields[0] in {"X", "Z", "x"}:
        raise ServiceRefused("launcher service is not live")
    return (int(fields[19]), root.stat().st_uid, _namespaces(root),
            Path(os.readlink(root / "exe")).name)


def read_game_service(focus):
    if not isinstance(focus, FocusedGame) or _process(focus.linux_pid)[0] != focus.linux_start:
        raise ServiceRefused("Game process epoch changed")
    uid = os.getuid()
    socket = Path(f"/run/user/{uid}/bus")
    st = socket.lstat()
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != uid:
        raise ServiceRefused("local user bus is unavailable")
    game = Path("/proc") / str(focus.linux_pid)
    namespaces = _namespaces(game)

    def call(method, value):
        return subprocess.run(["/usr/bin/busctl", f"--address=unix:path={socket}",
                               "--no-pager", "--timeout=500ms", "call",
                               "org.freedesktop.DBus", "/org/freedesktop/DBus",
                               "org.freedesktop.DBus", method, "s", value],
                              check=True, text=True, timeout=.75, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL).stdout.strip()

    def lookup_owner():
        reply = call("GetNameOwner", f"com.steampowered.App{APP_ID}")
        owner = re.fullmatch(r's "(:[0-9]+\.[0-9]+)"', reply)
        return owner.group(1) if owner else None

    def lookup_pid(owner):
        reply = re.fullmatch(r"u ([0-9]+)", call("GetConnectionUnixProcessID", owner))
        return int(reply.group(1)) if reply else None

    try:
        service = bind_owner(uid, namespaces, lookup_owner=lookup_owner,
                             lookup_pid=lookup_pid, process=_metadata)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise ServiceRefused("No verified per-title Steam Runtime service") from error
    if _process(focus.linux_pid)[0] != focus.linux_start or _namespaces(game) != namespaces:
        raise ServiceRefused("Game process epoch changed")
    return service
