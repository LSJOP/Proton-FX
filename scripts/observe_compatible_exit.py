"""Read-only wait-state snapshot for the bound DEV Compatible session."""
import argparse
import json
import os
from pathlib import Path
import time

from assemble_compatible import TOOL_ID
from dev_steam import steam_root
from select_compatible import JE

PROCESS = Path("/proc")


def optional(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return None


def threads(process):
    observed = []
    for task in sorted((process / "task").iterdir(), key=lambda item: int(item.name)):
        stat = optional(task / "stat")
        if not stat:
            continue
        fields = stat.rpartition(") ")[2].split()
        observed.append({"tid": int(task.name), "state": fields[0], "start": int(fields[19]),
                         "wchan": optional(task / "wchan"), "syscall": optional(task / "syscall")})
    return observed


def snapshot(steam, tool):
    root = steam / "compatibilitytools.d" / tool
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Expected the selected private tool")
    records = []
    for process in PROCESS.glob("[0-9]*"):
        try:
            if process.stat().st_uid != os.getuid():
                continue
            comm = optional(process / "comm")
            executable = Path(os.readlink(process / "exe"))
            if comm == "helldivers2.exe":
                maps = optional(process / "maps") or ""
                if f"{root}/" not in maps:
                    continue
                role = "game"
            elif executable.is_relative_to(root) and executable.name in {"wineserver", "FEXServer"}:
                role = executable.name
            else:
                continue
            records.append({"role": role, "pid": int(process.name), "threads": threads(process)})
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return {"clock_ns": time.monotonic_ns(), "tool": tool, "processes": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot-id", required=True)
    parser.add_argument("--tool", choices=(JE, TOOL_ID), default=TOOL_ID)
    args = parser.parse_args()
    try:
        steam = steam_root(args.boot_id, writable=False)
        if "protonfx.dev_native=1" not in (PROCESS / "cmdline").read_text().split():
            raise ValueError("Wait-state sampling requires the bound DEV Guest")
        print(json.dumps(snapshot(steam, args.tool)))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Compatible wait-state snapshot: {error}\n")


if __name__ == "__main__":
    main()
