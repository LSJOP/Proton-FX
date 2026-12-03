"""Read-only wait-state and optional memory snapshot for the bound DEV Guest."""
import argparse
import json
import os
from pathlib import Path
import re
import time

from assemble_compatible import MODULE, TOOL_ID
from dev_steam import steam_root
from select_compatible import JE

PROCESS = Path("/proc")
MAP_HEADER = re.compile(r"([0-9a-f]+)-([0-9a-f]+) (\S+) ([0-9a-f]+) \S+ (\d+)\s*(.*)")
MEMORY_FIELDS = {"Size", "Rss", "Pss", "Swap", "SwapPss"}


def optional(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return None


def identity(path):
    stat = optional(path / "stat")
    fields = stat.rpartition(") ")[2].split() if stat else []
    return (fields[0], int(fields[19])) if len(fields) > 19 else (None, None)


def mappings(text):
    for line in text.splitlines():
        header = MAP_HEADER.fullmatch(line)
        if header:
            start, end, permissions, offset, inode, name = header.groups()
            yield int(start, 16), int(end, 16), permissions, int(offset, 16), int(inode), name


def futex_location(syscall, maps):
    parts = (syscall or "").split()
    # Native AArch64 syscall numbers. futex_waitv starts with a vector pointer.
    if len(parts) < 2 or parts[0] not in {"98", "455"}:
        return None
    try:
        address = int(parts[1], 16)
    except ValueError:
        return None
    for start, end, permissions, offset, inode, name in maps:
        if start <= address < end:
            return {"mapping": name or None, "permissions": permissions, "inode": inode,
                    "offset": offset + address - start}
    return None


def threads(process, maps):
    observed = []
    for task in sorted((process / "task").iterdir(), key=lambda item: int(item.name)):
        state, start = identity(task)
        if start is None:
            continue
        wchan = optional(task / "wchan")
        syscall = optional(task / "syscall")
        if identity(task)[1] != start:
            continue
        observed.append({"tid": int(task.name), "state": state, "start": start,
                         "wchan": wchan, "syscall": syscall,
                         "futex_location": futex_location(syscall, maps)})
    return observed


def memory(path):
    data = optional(path / "smaps")
    if not data:
        return None
    groups = {}
    for line in data.splitlines():
        if header := MAP_HEADER.fullmatch(line):
            name = header[6]
            if "fexmemjit" in name.lower():
                label = "fex_jit"
            elif name == "[anon:wine-vprot]":
                label = "wine_vprot"
            else:
                label = "unnamed" if not name else "other"
            group = groups.setdefault(label, {"vmas": 0})
            group["vmas"] += 1
        elif (key := line.partition(":")[0]) in MEMORY_FIELDS and groups:
            group[key] = group.get(key, 0) + int(line.split()[1])
    return groups


def snapshot(steam, tool, include_memory=False):
    root = steam / "compatibilitytools.d" / tool
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Expected the selected private tool")
    # Current Compatible has a nested Proton tree. JE and early Compatible
    # expose files directly. Pressure Vessel may put the host path under /run/host.
    wine_roots = (root, root / "tool")
    game_modules = {str(path / MODULE) for path in wine_roots}
    server_binaries = {str(path / "files/bin/wineserver") for path in wine_roots}
    fex = str(root / "rf-fex/usr/bin/FEXServer")
    records = []
    for process in sorted(PROCESS.glob("[0-9]*"), key=lambda item: int(item.name)):
        try:
            if process.stat().st_uid != os.getuid():
                continue
            _, start = identity(process)
            if start is None:
                continue
            try:
                executable = os.readlink(process / "exe").removeprefix("/run/host")
            except (FileNotFoundError, PermissionError):
                executable = None
            comm = optional(process / "comm")
            if executable != fex and comm not in {"helldivers2.exe", "wineserver", "exe"}:
                continue
            maps = list(mappings(optional(process / "maps") or ""))
            names = {entry[-1].removeprefix("/run/host") for entry in maps}
            if comm == "helldivers2.exe" and names & game_modules:
                role = "game"
            elif executable in server_binaries or names & server_binaries:
                role = "wineserver"
            elif executable == fex:
                role = "FEXServer"
            else:
                continue
            record = {"role": role, "pid": int(process.name), "start": start,
                      "threads": threads(process, maps)}
            if include_memory:
                record["memory_kib"] = memory(process)
            if identity(process)[1] == start:
                records.append(record)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return {"clock_ns": time.monotonic_ns(), "wall_ns": time.time_ns(),
            "tool": tool, "processes": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot-id", required=True)
    parser.add_argument("--tool", choices=(JE, TOOL_ID), default=TOOL_ID)
    parser.add_argument("--memory", action="store_true", help="also summarize mapped resident and swapped pages")
    args = parser.parse_args()
    try:
        steam = steam_root(args.boot_id, writable=False)
        if "protonfx.dev_native=1" not in (PROCESS / "cmdline").read_text().split():
            raise ValueError("Wait-state sampling requires the bound DEV Guest")
        print(json.dumps(snapshot(steam, args.tool, args.memory)))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Compatible wait-state snapshot: {error}\n")


if __name__ == "__main__":
    main()
