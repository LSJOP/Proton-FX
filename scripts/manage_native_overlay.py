"""Manage the experimental FX overlay in the bound DEV Guest."""
import argparse
import hashlib
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import sys

from dev_steam import require_steam_stopped, steam_root
from protonfx_version import ROUTES, label_registration, tool_label

FX_PIN = "30db882e366ec0eb0b8ca16524ff43fb26c7eb03"
INSTALLER = Path("/usr/lib/steamac/steam-dxmt-arm64ec")
INSTALLER_HASH = "907bdc3b5300a39f0d92a46f67a2b833774536f2e2ed486d16094f459263359c"
TOOL_ID = ROUTES["native"][0]
TOOL_DIR = "proton-fx-native-experimental"
PREFIX_SETUP = """#!/bin/sh
case ${STEAM_COMPAT_DATA_PATH:-} in
    /*) ;;
    *) echo 'Proton-FX needs a Steam compatdata path' >&2; exit 1 ;;
esac
export STEAM_COMPAT_DATA_PATH="${STEAM_COMPAT_DATA_PATH%/}-proton-fx-native"
[ ! -L "$STEAM_COMPAT_DATA_PATH" ] || exit 1
mkdir -p "$STEAM_COMPAT_DATA_PATH" || exit 1
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_installer(path):
    if digest(path) != INSTALLER_HASH:
        raise ValueError("Installed FX Overlay does not match the accepted source")
    loader = importlib.machinery.SourceFileLoader("fx_overlay", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    overlay = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    loader.exec_module(overlay)
    overlay.NAME = TOOL_ID
    overlay.RECEIPT = ".proton-fx-native.json"
    overlay.RUN = PREFIX_SETUP + overlay.RUN.removeprefix("#!/bin/sh\n")
    return overlay


def verify_payload(overlay, payload):
    receipt = json.loads((payload / "receipt.json").read_text())
    expected = {
        str(path.relative_to(payload)): digest(path)
        for path in overlay.payload_files(payload)
    }
    if receipt["fx_commit"] != FX_PIN or receipt["sha256"] != expected:
        raise ValueError("Payload checksum or FX source pin mismatch")


def manage(overlay, operation, steam, payload=None):
    stock = steam / "steamapps/common/Proton 11.0 (ARM64)"
    tool_root = steam / "compatibilitytools.d"
    target = tool_root / TOOL_DIR
    disabled = steam / (TOOL_DIR + ".disabled")
    for path in (stock, tool_root, target, disabled):
        if path.resolve() != path:
            raise ValueError(f"Unexpected symlink in managed path: {path}")
    if target.exists() and not (target / overlay.RECEIPT).is_file():
        raise ValueError("Existing experimental tool has no Proton-FX receipt")
    manifest = target / "compatibilitytool.vdf"
    if operation == "check":
        if payload is None:
            raise ValueError("--payload is required for check")
        verify_payload(overlay, payload)
        if not overlay.available(stock, target):
            raise ValueError("Experimental tool layout or stock Proton receipt is invalid")
        registration = manifest.read_text()
        if f'"{TOOL_ID}"' not in registration or f'"display_name" "{tool_label("native")}"' not in registration:
            raise ValueError("Experimental tool registration is invalid")
        if (target / "tool/run").read_text() != overlay.RUN:
            raise ValueError("Experimental tool prefix binding is invalid")
        for name in overlay.DXVK:
            relative = f"aarch64-windows/{name}.dll"
            original = (payload / relative).read_bytes()
            deployed = target / "tool/files/lib/wine/dxvk" / relative
            if deployed.read_bytes() != original[:64] + bytes(16) + original[80:]:
                raise ValueError(f"Installed tool checksum mismatch: {relative}")
        for arch in ("aarch64-windows", "x86_64-windows", "aarch64-unix"):
            filename = "winemetal.so" if arch.endswith("-unix") else "winemetal.dll"
            source_arch = "aarch64-unix" if arch.endswith("-unix") else "aarch64-windows"
            if digest(target / "tool/dxmt" / arch / filename) != digest(payload / source_arch / filename):
                raise ValueError(f"Installed tool checksum mismatch: {arch}/{filename}")
        return
    require_steam_stopped()
    if overlay.in_use(target):
        raise ValueError("Experimental tool is in use")
    if operation == "label":
        if not overlay.available(stock, target) or (target / "tool/run").read_text() != overlay.RUN:
            raise ValueError("Experimental tool layout or prefix binding is invalid")
        label_registration(manifest, "native")
        return
    if operation == "disable":
        if target.exists():
            if disabled.exists():
                raise ValueError("Existing disabled tool must be archived before disabling again")
            target.rename(disabled)
        return
    if payload is None:
        raise ValueError("--payload is required for install")
    verify_payload(overlay, payload)
    overlay.install(stock, payload, target)
    label_registration(manifest, "native")
    manage(overlay, "check", steam, payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "check", "disable", "label"))
    parser.add_argument("--boot-id", required=True, help="boot ID read from the bound DEV Guest")
    parser.add_argument("--payload", type=Path)
    args = parser.parse_args()
    try:
        steam = steam_root(args.boot_id, args.operation != "check")
        manage(load_installer(INSTALLER), args.operation, steam, args.payload)
        print(f"Proton-FX overlay {args.operation}: OK · {tool_label('native')}")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Proton-FX overlay: {exc}\n")


if __name__ == "__main__":
    main()
