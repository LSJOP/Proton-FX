#!/usr/bin/env python3
"""Emit the bounded read-only Guest probe for the owned FX SSH transport.

The owner pipes this output to `python3 -I -B -` inside the verified Guest.
This script never obtains credentials, starts FX/Wine, activates D-Bus
services or writes to the Guest. A positive result is not a window binding.
"""
import inspect
from pathlib import Path
import subprocess

MODULES = ("fxfg_guest_focus", "fxfg_wineserver_identity", "fxfg_steam_container_service")


def probe(read_focus, read_service):
    """Bracket one bounded ownership attempt with independent current focus."""
    try:
        before = read_focus()
    except (OSError, ValueError, subprocess.SubprocessError):
        return "focus_unverified"
    try:
        service = read_service(before)
    except (OSError, ValueError, subprocess.SubprocessError):
        service = None
    try:
        if read_focus() != before:
            return "focus_unverified"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "focus_unverified"
    return "verified_service" if service is not None else "no_verified_service"


def make_payload():
    root = Path(__file__).resolve().parent
    lines = [
        "import json, signal, subprocess, sys, types",
        "class ProbeDeadline(Exception): pass",
        "def deadline(*args):",
        "    raise ProbeDeadline",
        "signal.signal(signal.SIGALRM, deadline)",
        "signal.alarm(8)",
    ]
    for name in MODULES:
        source = (root / f"{name}.py").read_text(encoding="utf-8")
        lines += [
            f"module = types.ModuleType({name!r})",
            f"sys.modules[{name!r}] = module",
            f"exec(compile({source!r}, {name!r} + '.py', 'exec'), vars(module))",
        ]
    lines += [
        "from fxfg_guest_focus import read_scoped_focus",
        "from fxfg_steam_container_service import read_game_service",
        inspect.getsource(probe),
        "try:",
        "    result = probe(read_scoped_focus, read_game_service)",
        "except ProbeDeadline:",
        '    result = "probe_timeout"',
        "finally:",
        "    signal.alarm(0)",
        'print(json.dumps({"schema": 1, "status": result, "proves_window_binding": False}))',
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(make_payload(), end="")
