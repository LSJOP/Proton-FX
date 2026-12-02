"""Install or update the tested Compatible module in the bound DEV Steam root."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from dev_steam import require_steam_stopped, steam_root
from protonfx_version import ROOT, ROUTES, label_registration, sha256, tool_label, version

TOOL_ID = ROUTES["compatible"][0]
STOCK_ID = "proton-je-11.0-20261014-3-dxmt-local"
MODULE = Path("files/lib/wine/x86_64-unix/ntdll.so")
RECEIPT = ".proton-fx-compatible.json"
RUN = """#!/bin/sh
set -eu
case "$STEAM_COMPAT_DATA_PATH" in /*) ;; *) exit 2 ;; esac
export STEAM_COMPAT_DATA_PATH="${STEAM_COMPAT_DATA_PATH%/}-proton-fx-reclaim"
test ! -L "$STEAM_COMPAT_DATA_PATH"
exec "$(dirname "$0")/proton" "$@"
"""


def lock():
    path = Path(__file__).with_name("compatible.json")
    if not path.is_file():
        path = ROOT / "manifests/compatible.json"
    return json.loads(path.read_text())


def private_file(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Expected a private regular file: {path}")
    return path


def atomic_write(path, content, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        staged.write(content)
    temp = Path(staged.name)
    try:
        temp.chmod(mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def check_layout(target):
    manifest = private_file(target / "compatibilitytool.vdf")
    command = private_file(target / "toolmanifest.vdf").read_text()
    runner = private_file(target / "run-proton-fx")
    if f'"{TOOL_ID}"' not in manifest.read_text() or '"/run-proton-fx %verb%"' not in command:
        raise ValueError("Unexpected Compatible registration")
    if runner.read_text() != RUN or not runner.stat().st_mode & 0o100:
        raise ValueError("Unexpected Compatible Prefix wrapper")
    return manifest


def manage(operation, steam, module=None):
    components = lock()
    provenance = components["wine"]
    expected = provenance["tested_ntdll_sha256"]
    tools = steam / "compatibilitytools.d"
    target, stock = tools / TOOL_ID, tools / STOCK_ID
    inactive = steam / f".{TOOL_ID}.disabled"
    for path in (tools, target, stock, inactive):
        if path.resolve() != path:
            raise ValueError(f"Unexpected symlink in managed path: {path}")
    if operation == "check":
        manifest = check_layout(target)
        if sha256(private_file(target / MODULE)) != expected:
            raise ValueError("Compatible Wine module differs from the tested artifact")
        if f'"{tool_label("compatible")}"' not in manifest.read_text():
            raise ValueError("Compatible registration needs the current project label")
        return

    require_steam_stopped()
    if operation == "enable":
        if target.exists() or sha256(private_file(inactive / MODULE)) != expected:
            raise ValueError("Expected the current Compatible tool in the disabled directory")
        manifest = check_layout(inactive)
        label_registration(manifest, "compatible")
        inactive.rename(target)
        return
    if operation == "disable":
        if target.exists():
            check_layout(target)
            if inactive.exists():
                raise ValueError("Previous disabled tool already exists")
            target.rename(inactive)
        return

    if sha256(private_file(stock / MODULE)) != provenance["stock_ntdll_sha256"]:
        raise ValueError("Stable rollback Wine differs from the tested source installation")
    if sha256(private_file(stock / "files/lib/wine/dxvk/x86_64-windows/d3d11.dll")) != components["dxmt"]["d3d11_sha256"]:
        raise ValueError("The stable source installation has a different DXMT overlay")
    if module is not None and sha256(module) != expected:
        raise ValueError("The input Wine artifact differs from the tested build")
    receipt = json.dumps({"version": version(), "ntdll_sha256": expected}, indent=2).encode() + b"\n"

    if target.exists():
        manifest = check_layout(target)
        installed = private_file(target / MODULE)
        found = sha256(installed)
        if found != expected:
            recorded = json.loads(private_file(target / RECEIPT).read_text())["ntdll_sha256"]
            if module is None or found != recorded:
                raise ValueError("Provide the tested Wine artifact for a managed upgrade")
            atomic_write(installed, module.read_bytes(), 0o755)
        label_registration(manifest, "compatible")
        atomic_write(target / RECEIPT, receipt)
    else:
        if module is None:
            raise ValueError("Provide --module for a clean Compatible install")
        with tempfile.TemporaryDirectory(dir=tools, prefix=".proton-fx-stage-") as directory:
            staged = Path(directory) / TOOL_ID
            shutil.copytree(stock, staged, symlinks=True)
            # Steam reads the ID and label from the VDF and invokes the normal Proton entry point.
            manifest = private_file(staged / "compatibilitytool.vdf")
            text = manifest.read_text()
            if text.count(f'"{STOCK_ID}"') < 1:
                raise ValueError("Missing stock compatibility-tool ID")
            manifest.write_text(text.replace(f'"{STOCK_ID}"', f'"{TOOL_ID}"', 1))
            command = private_file(staged / "toolmanifest.vdf")
            text = command.read_text()
            if text.count('"/proton %verb%"') != 1:
                raise ValueError("Missing stock Proton entry point")
            command.write_text(text.replace('"/proton %verb%"', '"/run-proton-fx %verb%"', 1))
            atomic_write(staged / "run-proton-fx", RUN.encode(), 0o755)
            atomic_write(private_file(staged / MODULE), module.read_bytes(), 0o755)
            label_registration(manifest, "compatible")
            atomic_write(staged / RECEIPT, receipt)
            check_layout(staged)
            staged.rename(target)
    manage("check", steam)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "check", "disable", "enable"))
    parser.add_argument("--boot-id", required=True, help="boot ID read from the bound DEV Guest")
    parser.add_argument("--module", type=Path)
    args = parser.parse_args()
    try:
        steam = steam_root(args.boot_id, args.operation != "check")
        manage(args.operation, steam, args.module)
        print(f"{tool_label('compatible')} · {args.operation}: OK")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Proton-FX Compatible: {exc}\n")


if __name__ == "__main__":
    main()
