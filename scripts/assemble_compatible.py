"""Assemble Compatible from locked, separately acquired inputs."""
import json
from pathlib import Path
import shutil
import struct
import tarfile

from protonfx_version import sha256, tool_label, version

TOOLS = Path(__file__).resolve().parent
TOOL_ID = "proton-fx-compatible-reclaim"
WINE = Path("files/lib/wine")
MODULE = WINE / "x86_64-unix/ntdll.so"
PREFIX_METAL = Path("files/share/default_pfx/drive_c/windows/system32/winemetal.dll")
RECEIPT = ".proton-fx-compatible.json"
DXVK = WINE / "dxvk/x86_64-windows"
STANDALONE_SCHEMA = 2


FXFG_MODULES = ("fxfg_steam_session", "fxfg_guest_deploy", "fxfg_guest_runtime_pair",
                "fxfg_guest_launch", "fxfg_guest_seqpacket", "fxfg_guest_endpoint", "fxfg_guest_focus")


def manifest():
    lock_path = TOOLS / "compatible.json"
    if not lock_path.is_file():
        lock_path = TOOLS.parent / "manifests/compatible.json"
    return json.loads(lock_path.read_text())


def verified(path, expected):
    if path.resolve() != path or not path.is_file() or sha256(path) != expected:
        raise ValueError(f"Missing component or SHA-256 mismatch: {path}")
    return path


def check_machine(data, expected, name):
    if data.startswith(b"\x7fELF") and data[4:6] == bytes([2, 1]):
        found = struct.unpack_from("<H", data, 18)[0]
    elif data.startswith(b"MZ"):
        offset = struct.unpack_from("<I", data, 0x3c)[0]
        found = struct.unpack_from("<H", data, offset + 4)[0] if data[offset:offset+4] == b"PE\0\0" else 0
    else:
        found = 0
    if found != expected:
        raise ValueError(f"Incompatible component architecture: {name}")


def copy_component(source, destination, mode):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.parent.resolve() != destination.parent:
        raise ValueError(f"Unexpected symlink in destination: {destination}")
    destination.unlink(missing_ok=True)
    shutil.copyfile(source, destination)
    destination.chmod(mode)


def stage_native_dxmt(data, destination):
    check_machine(data, 0x8664, destination.name)
    if destination.parent.resolve() != destination.parent:
        raise ValueError("Unexpected DXVK directory")
    # Match FX's legacy overlay: Proton loads these as native DXVK DLLs.
    destination.unlink(missing_ok=True)
    destination.write_bytes(data[:64] + bytes(16) + data[80:])


def assemble(stage, archive, rf, fx_payload, module):
    components = manifest()
    je = components["proton_je"]
    w = components["wine"]
    verified(archive, je["archive_sha256"])
    verified(module, w["tested_ntdll_sha256"])
    check_machine(module.read_bytes(), 62, "patched ntdll.so")
    base = je["archive_name"].removesuffix(".tar.xz")
    with tarfile.open(archive) as source:
        members = source.getmembers()
        if any(Path(member.name).parts[:1] != (base,) for member in members):
            raise ValueError("Unexpected Proton-JE archive root")
        source.extractall(stage, members=members, filter="data")
    tool = stage / "tool"
    (stage / base).rename(tool)
    verified(tool / MODULE, w["stock_ntdll_sha256"])
    copy_component(module, tool / MODULE, 0o755)

    for relative, expected in components["fx"]["dxmt_source_sha256"].items():
        source = verified(fx_payload / relative, expected)
        dll = Path(relative).name
        if dll in {"d3d11.dll", "dxgi.dll", "d3d10core.dll"}:
            stage_native_dxmt(source.read_bytes(), tool / DXVK / dll)
        else:
            check_machine(source.read_bytes(), 62 if dll.endswith(".so") else 0x8664, dll)
            copy_component(source, tool / WINE / relative, 0o755 if dll.endswith(".so") else 0o644)
    for name in ("d3d11", "dxgi", "d3d10core"):
        verified(tool / DXVK / f"{name}.dll", components["dxmt"][f"{name}_sha256"])
    prefix_metal = tool / PREFIX_METAL
    prefix_metal.symlink_to("../../../../../lib/wine/x86_64-windows/winemetal.dll")

    for relative, (expected, mode) in components["fex"]["files"].items():
        source = verified(rf / relative, expected)
        copy_component(source, stage / "rf-fex" / relative, mode)
    check_machine((stage / "rf-fex/usr/bin/FEX").read_bytes(), 183, "RF FEX")
    server = verified(tool / "files/bin/wineserver", w["wineserver_sha256"])
    check_machine(server.read_bytes(), 62, "wineserver")
    entry_files = ["run-proton-fx", "compatible_profile.py", *(name + ".py" for name in FXFG_MODULES)]
    for name in entry_files:
        shutil.copy2(TOOLS / name, stage / name)
    # The Linux Runtime is invoked by our entry point so its emulator is selected
    # before pressure-vessel starts. Keep Steam's normal Proton verbs.
    (stage / "toolmanifest.vdf").write_text(
        '"manifest"\n{\n  "version" "2"\n  "commandline" "/run-proton-fx %verb%"\n'
        '  "use_sessions" "1"\n  "compatmanager_layer_name" "proton"\n}\n')
    (stage / "compatibilitytool.vdf").write_text(
        f'"compatibilitytools"\n{{\n  "compat_tools"\n  {{\n    "{TOOL_ID}"\n    {{\n'
        f'      "install_path" "."\n      "display_name" "{tool_label("compatible")}"\n'
        '      "from_oslist" "windows"\n      "to_oslist" "linux"\n    }\n  }\n}\n')
    critical = [
        *entry_files, "toolmanifest.vdf", "compatibilitytool.vdf",
        "tool/proton", "tool/version", "tool/files/bin/wine", "tool/files/bin/wineserver",
        f"tool/{MODULE}", *(f"tool/{DXVK}/{name}.dll" for name in ("d3d11", "dxgi", "d3d10core")),
        *(f"tool/{WINE}/{name}" for name in ("x86_64-unix/winemetal.so", "x86_64-windows/winemetal.dll")),
        *(f"rf-fex/{name}" for name in components["fex"]["files"]),
    ]
    receipt = {
        "schema": STANDALONE_SCHEMA, "version": version(), "tool": TOOL_ID,
        "display_name": tool_label("compatible"),
        "sha256": {relative: sha256(stage / relative) for relative in critical},
    }
    (stage / RECEIPT).write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt
