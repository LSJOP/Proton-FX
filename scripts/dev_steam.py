"""Resolve the isolated DEV Steam root before compatibility-tool writes."""
import os
from pathlib import Path
import platform


def steam_root(boot_id, writable, require_dev=True):
    if (platform.system(), platform.machine()) != ("Linux", "aarch64") or os.geteuid() == 0:
        raise ValueError("Run as the ordinary user in the authenticated ARM64 FX Guest")
    if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != boot_id:
        raise ValueError("Guest boot identity changed")
    if writable:
        cmdline = Path("/proc/cmdline").read_text().split()
        if require_dev and ("protonfx.dev_native=1" not in cmdline or "steamac.ssh=0" not in cmdline):
            raise ValueError("Compatibility-tool writes require the bound DEV launch")
        mounts = Path("/proc/self/mountinfo").read_text().splitlines()
        if any(" - virtiofs " in mount for mount in mounts):
            raise ValueError("Disconnect host filesystem shares before writing")
    home = Path.home().resolve()
    steam = (home / ".local/share/Steam").resolve(strict=True)
    if not steam.is_relative_to(home):
        raise ValueError("Expected a private Steam root under the DEV home")
    return steam


def require_steam_stopped():
    for process in Path("/proc").glob("[0-9]*/comm"):
        try:
            name = process.read_text().strip()
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if name in {"steam", "steamwebhelper", "helldivers2.exe", "reaper"}:
            raise ValueError("Exit DEV Steam before managing its compatibility tools")
