"""Assemble the separate FX 1.10.1 Compatible Beta from a sealed local layer."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

from fxfg_guest_deploy import require, LIB, PULSE, read

LOCK = "fxfg-compatible-beta1.json"
MOUNT = Path("/run/steamac/layer")
PULSE_BASE = "01029934d6f53641e9a07cbe8fbff59326651e33e574c8f1752134a16ebb26b4"


def contract(archive):
    with zipfile.ZipFile(archive) as z:
        return json.loads(z.read(LOCK))


def inventory(pins):
    return hashlib.sha256(json.dumps(pins, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_base(root, pins, lock):
    require(inventory(pins) in lock["baseInventorySHA256"].values())
    for name, digest in pins.items():
        read(root / name, digest, 256 << 20)
    read(root / LIB / PULSE, PULSE_BASE, 16 << 20)


def sealed():
    fields = subprocess.check_output(
        ["/usr/bin/findmnt", "-rn", "--mountpoint", str(MOUNT), "-o", "SOURCE,OPTIONS"],
        text=True, timeout=3).split()
    require(len(fields) == 2 and Path(fields[0]).is_block_device() and "ro" in fields[1].split(","))
    return MOUNT / "usr/lib/steamac/dxmt"


def renderer(layer, lock):
    for name, pair in lock["layer"].items():
        source = layer / name
        require(source.resolve(strict=True) == source and source.is_file()
                and 0 < source.stat().st_size <= 16 << 20)
        data = source.read_bytes()
        require(hashlib.sha256(data).hexdigest() == pair["source"])
        if source.name in ("d3d11.dll", "dxgi.dll", "d3d10core.dll"):
            # The same 16-byte marker removal as assemble_compatible.stage_native_dxmt.
            require(data[64:80] == b"Wine builtin DLL")
            data = data[:64] + bytes(16) + data[80:]
            name = "dxvk/" + name
        require(hashlib.sha256(data).hexdigest() == pair["installed"])
        yield str(LIB / name), data, pair["installed"]


def assemble(candidate, info, lock, layer):
    pins = info["sha256"]
    verify_base(candidate, pins, lock)
    for relative, data, pin in renderer(layer, lock):
        path = candidate / relative
        require(relative in pins and path.resolve() == path and path.stat().st_nlink == 1)
        path.unlink()
        with path.open("xb") as out:
            out.write(data)
        path.chmod(0o755 if relative.endswith(".so") else 0o644)
        read(path, pin, 16 << 20)
        pins[relative] = pin
    info.pop("renderer_candidate", None)
    info["version"] = lock["version"]
    info["display_name"] = "Proton-FX Compatible v" + lock["version"]
    registration = candidate / "compatibilitytool.vdf"
    text = registration.read_text()
    require(text.count("Proton-FX Compatible v0.3.2") == 1)
    registration.write_text(text.replace("Proton-FX Compatible v0.3.2", info["display_name"]))
    pins[registration.name] = hashlib.sha256(registration.read_bytes()).hexdigest()
    pins[str(LIB / PULSE)] = PULSE_BASE


def verify_active(root, entries, lock, layer):
    info = json.loads(read(root / ".proton-fx-compatible.json", limit=8192))
    require(info["version"] == lock["version"] and inventory(info["sha256"]) == lock["installedInventorySHA256"])
    for name, digest in info["sha256"].items():
        read(root / name, digest, 256 << 20)
    for relative, _, pin in renderer(layer, lock):
        require(info["sha256"][relative] == pin)
        read(root / relative, pin, 16 << 20)
    for name, data in entries.items():
        require(read(root / name, limit=2 << 20) == data)
