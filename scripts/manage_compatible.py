"""Install, check, disable, enable or roll back standalone Compatible on FX."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

from assemble_compatible import (
    MODULE, PREFIX_METAL, RECEIPT, STANDALONE_SCHEMA, TOOL_ID, assemble, verified,
)
from dev_steam import require_steam_stopped, steam_root
from protonfx_version import tool_label

LAYER = Path("/run/steamac/layer")
FX_PAYLOAD = LAYER / "usr/lib/steamac/dxmt"


def signed_layer_payload():
    mount = subprocess.check_output(
        ["findmnt", "-rn", "--mountpoint", str(LAYER), "-o", "SOURCE,OPTIONS"], text=True
    ).split()
    if len(mount) != 2 or "ro" not in mount[1].split(",") or not Path(mount[0]).is_block_device():
        raise ValueError("FX read-only layer is unavailable")
    return FX_PAYLOAD


def check(target, allow_legacy=False):
    reader = target / RECEIPT
    if reader.resolve() != reader or not reader.is_file():
        raise ValueError("Proton-FX Compatible is not installed or has no managed receipt")
    receipt = json.loads(reader.read_text())
    if receipt.get("schema") != STANDALONE_SCHEMA:
        if allow_legacy and "ntdll_sha256" in receipt:
            verified(target / MODULE, receipt["ntdll_sha256"])
            return receipt
        raise ValueError("Install the standalone Proton-FX Compatible runtime")
    files = receipt["sha256"]
    required = {"run-proton-fx", "tool/proton", "toolmanifest.vdf", "compatibilitytool.vdf",
                f"tool/{MODULE}", "tool/files/bin/wineserver", "rf-fex/usr/bin/FEX",
                "rf-fex/emulator.json"}
    if (receipt.get("tool") != TOOL_ID or not required <= files.keys()
            or not re.fullmatch(r"[0-9][0-9A-Za-z.+-]*", receipt["version"])):
        raise ValueError("Invalid Proton-FX component receipt")
    for relative, digest in files.items():
        path = target / relative
        if not path.is_relative_to(target) or ".." in Path(relative).parts:
            raise ValueError("Outside path in Proton-FX component receipt")
        verified(path, digest)
    metal = target / "tool" / PREFIX_METAL
    if metal.resolve(strict=True) != target / "tool/files/lib/wine/x86_64-windows/winemetal.dll":
        raise ValueError("Invalid Proton-FX WineMetal Prefix entry")
    if (not os.access(target / "run-proton-fx", os.X_OK)
            or f'"{TOOL_ID}"' not in (target / "compatibilitytool.vdf").read_text()):
        raise ValueError("Invalid Proton-FX Steam registration")
    return receipt


def swap(target, incoming, backup):
    if backup.exists():
        raise ValueError(f"Keep or move the existing rollback before replacing it: {backup}")
    if target.exists():
        target.rename(backup)
    try:
        incoming.rename(target)
    except OSError:
        if backup.exists():
            backup.rename(target)
        raise


def manage(operation, steam, archive=None, rf=None, module=None):
    tools = steam / "compatibilitytools.d"
    target = tools / TOOL_ID
    state = steam / f".{TOOL_ID}"
    inactive, previous = state / "disabled", state / "previous"
    outgoing = state / "interrupted-switch"
    for path in (tools, target, state, inactive, previous, outgoing):
        if path.resolve() != path:
            raise ValueError(f"Unexpected symlink in managed path: {path}")
    if operation == "check":
        return check(target)
    require_steam_stopped()
    tools.mkdir(exist_ok=True)
    state.mkdir(mode=0o700, exist_ok=True)
    with (state / "lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_steam_stopped()
        if outgoing.exists():
            check(outgoing, allow_legacy=True)
            if not target.exists():
                outgoing.rename(target)
            else:
                archive = Path(tempfile.mkdtemp(dir=state, prefix="retained-"))
                outgoing.rename(archive / "tool")
        if target.exists():
            current = check(target, allow_legacy=True)
        else:
            current = None
        if operation == "disable":
            if inactive.exists() or not current:
                raise ValueError("Expected an active tool and an empty disabled slot")
            target.rename(inactive)
            return current
        if operation == "uninstall":
            candidate = inactive if not current else target
            installed = check(candidate, allow_legacy=True)
            shutil.rmtree(candidate)
            return installed
        if operation in ("enable", "rollback"):
            incoming = inactive if operation == "enable" else previous
            candidate = check(incoming, allow_legacy=True)
            if operation == "enable" and current:
                raise ValueError("The Proton-FX tool is already active")
            if current:
                swap(target, incoming, outgoing)
                outgoing.rename(incoming)
            else:
                incoming.rename(target)
            return candidate
        if not (archive and rf and module):
            raise ValueError("Install requires the locked JE archive, RF FEX tree and Wine module")
        if inactive.exists():
            raise ValueError("Enable the disabled Proton-FX tool before updating it")
        with tempfile.TemporaryDirectory(dir=state, prefix="stage-") as directory:
            staged = Path(directory) / "runtime"
            staged.mkdir()
            assemble(staged, archive, rf, signed_layer_payload(), module)
            result = check(staged)
            if current and result == current:
                return result
            require_steam_stopped()
            if previous.exists():
                check(previous, allow_legacy=True)
                archive = Path(tempfile.mkdtemp(dir=state, prefix="retained-"))
                parked = archive / "tool"
                previous.rename(parked)
                try:
                    swap(target, staged, previous)
                except OSError:
                    parked.rename(previous)
                    raise
            else:
                swap(target, staged, previous)
            return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "check", "disable", "enable", "rollback", "uninstall"))
    parser.add_argument("--boot-id", required=True, help="boot ID read from the authenticated FX Guest")
    parser.add_argument("--fx-guest", action="store_true", help="explicitly allow installation in the current signed-layer FX Guest")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--rf-fex", type=Path)
    parser.add_argument("--module", type=Path, default=Path(__file__).with_name("ntdll.so"))
    args = parser.parse_args()
    try:
        steam = steam_root(args.boot_id, args.operation != "check", require_dev=not args.fx_guest)
        if args.fx_guest:
            signed_layer_payload()
        result = manage(args.operation, steam, *(p.absolute() if p else None for p in
                         (args.archive, args.rf_fex, args.module)))
        print(json.dumps(result) if args.operation == "check" else
              f"{result.get('display_name', tool_label('compatible'))} · {args.operation}: OK")
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Proton-FX Compatible: {error}\n")


if __name__ == "__main__":
    main()
