"""Read-only Guest half of the FXFG AppID/XID/Linux process join.

FX 1.10.1's progress agent reads Gamescope focus from the :0 root. Its
game XID is from a different Xwayland connection (:1 in this configuration).
The same number on :0 is not proof of the game window. This module never
sends an X event, writes a Guest file or claims a Wine HWND.
"""
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import re
import subprocess
import uuid


APP_ID = 553850
_GAME_SCOPE = re.compile(r"app-steam-app553850-[0-9]+\.scope\Z")


class FocusRefused(ValueError):
    pass


@dataclass(frozen=True)
class FocusedGame:
    boot: str
    xid: int
    linux_pid: int
    linux_start: int


def _number(text, key):
    if not isinstance(text, str) or len(text) > 4096:
        raise FocusRefused("X property unavailable")
    found = []
    for line in text.splitlines():
        if line.startswith(key + "("):
            match = re.fullmatch(re.escape(key) + r"\(CARDINAL\) = (0x[0-9a-fA-F]+|[0-9]+)", line)
            if match is None:
                raise FocusRefused("unexpected X property type")
            word = match.group(1)
            found.append(int(word, 16 if word.startswith("0x") else 10))
    if len(found) != 1 or not 0 < found[0] < 2**32:
        raise FocusRefused("missing or ambiguous X property")
    return found[0]


def read_game_focus(boot, game_display, *, xprop, process):
    try:
        if not isinstance(boot, str) or str(uuid.UUID(boot)) != boot or game_display != ":1":
            raise FocusRefused("unknown Guest scope")
    except ValueError as e:
        raise FocusRefused("unknown Guest scope") from e

    def root():
        text = xprop(":0", None)
        if _number(text, "GAMESCOPE_FOCUSED_APP") != APP_ID:
            raise FocusRefused("game not in foreground")
        return _number(text, "GAMESCOPE_FOCUSED_WINDOW")

    def owner(xid):
        text = xprop(game_display, xid)
        # Real FX Wine windows can omit this optional Gamescope hint. An
        # explicit foreign or malformed AppID rejects the read. A confirmed
        # absent hint needs the same foreground AppID, exact XID and the
        # independently checked live PID in the exact Steam AppID scope.
        hints = [line for line in text.splitlines() if line.startswith(("STEAM_GAME(", "STEAM_GAME:"))]
        absent = (len(hints) == 1 and re.fullmatch(
            r"STEAM_GAME:\s+(?:not found\.|no such atom on any window\.)", hints[0]))
        if not absent and _number(text, "STEAM_GAME") != APP_ID:
            raise FocusRefused("Xwayland window is not the game")
        return _number(text, "_NET_WM_PID")

    xid = root()
    pid = owner(xid)
    before = process(pid)
    if root() != xid or owner(xid) != pid or process(pid) != before:
        raise FocusRefused("Xwayland focus or Linux process lifetime changed")
    linux_start, cgroup, display = before
    if (type(linux_start) is not int or linux_start <= 0 or display not in (game_display, game_display + ".0")
            or not isinstance(cgroup, str) or not cgroup.startswith("/")
            or not any(_GAME_SCOPE.fullmatch(item) for item in cgroup.split("/"))):
        raise FocusRefused("Linux process is outside this Steam AppID/display")
    return FocusedGame(boot, xid, pid, linux_start)


def _xprop(display, xid):
    if xid is None:
        args = ["-root", "-f", "GAMESCOPE_FOCUSED_WINDOW", "32x",
                "GAMESCOPE_FOCUSED_APP", "GAMESCOPE_FOCUSED_WINDOW"]
    else:
        args = ["-id", hex(xid), "STEAM_GAME", "_NET_WM_PID"]
    env = {key: os.environ[key] for key in ("HOME", "XAUTHORITY", "XDG_RUNTIME_DIR") if key in os.environ}
    env["LC_ALL"] = "C"
    return subprocess.run(["/usr/bin/xprop", "-display", display, *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, timeout=.35, env=env).stdout


def _process(pid):
    root = Path("/proc") / str(pid)
    if root.stat().st_uid != os.getuid():
        raise FocusRefused("not the scoped account")
    stat_line = (root / "stat").read_text()
    head, sep, fields = stat_line.rpartition(") ")
    cols = fields.split()
    if (not sep or head != f"{pid} (helldivers2.exe" or len(cols) < 20
            or cols[0] in ("Z", "X", "x")):
        raise FocusRefused("not a live game process")
    groups = [row[3:] for row in (root / "cgroup").read_text().splitlines() if row.startswith("0::")]
    if len(groups) != 1:
        raise FocusRefused("Steam cgroup unknown")
    with (root / "environ").open("rb") as env_file:
        env = env_file.read(262145)
    if len(env) > 262144:
        raise FocusRefused("process environment too large")
    displays = [item[8:].decode("ascii") for item in env.split(b"\0") if item.startswith(b"DISPLAY=")]
    if len(displays) != 1:
        raise FocusRefused("Xwayland connection unknown")
    return int(cols[19]), groups[0], displays[0]


def read_scoped_focus():
    boot_id = Path("/proc/sys/kernel/random/boot_id")
    boot = boot_id.read_text().strip()
    focus = read_game_focus(boot, ":1", xprop=_xprop, process=_process)
    if boot_id.read_text().strip() != boot:
        raise FocusRefused("Guest restarted")
    return focus


def main():
    # Run through the owned, authenticated Guest channel; this output alone
    # cannot generate an admission or publish any FPS.
    try:
        focus = read_scoped_focus()
    except (OSError, ValueError, subprocess.SubprocessError):
        return 2
    print(json.dumps({"schema": 1, "appid": APP_ID, **asdict(focus)}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
