"""DEV upgrade path for an already installed, fully pinned Compatible Beta.1."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import fxfg_compatible as beta
import fxfg_guest_deploy as guest

from fxfg_guest_deploy import require

SOURCES = {
    "x86_64-unix/winemetal.so": "187eb37633f1f56b18959636975579fb0584bba30e4bd3c23d49f9bf8b691a37",
    "x86_64-windows/d3d10core.dll": "a8989f85ebd9bf44f571d6983a0ced9fa77e612c3a0cd9ebea0591f5ce224f68",
    "x86_64-windows/d3d11.dll": "c6e454aede679ec074fa8732f15876f0b160a10661cd0ac7e94d8a40c688cbe8",
    "x86_64-windows/dxgi.dll": "3f203e56806e4fceb7228fb145727efac280d093bed0134a707899e965ccd7c5",
    "x86_64-windows/winemetal.dll": "6d6c5bea44c3350566c01e49cc744e47b7a303396bbc5d8c144600078b63ae28",
}


def verify_retained(layer, lock, root, entries, sources=None):
    if sources is None:
        sources = SOURCES
    # Only the sealed layer changed. Never mix these five files into the
    # already verified Beta.1 inventory or use them for a fresh installation.
    info = json.loads(guest.read(root / ".proton-fx-compatible.json", limit=8192))
    pins = info["sha256"]
    require(info["version"] == lock["version"] and beta.inventory(pins) == lock["installedInventorySHA256"])
    for name, pin in pins.items():
        guest.read(root / name, pin, 256 << 20)
    for name, data in entries.items():
        require(guest.read(root / name, limit=2 << 20) == data)
    require(set(lock["layer"]) == set(sources))
    for name, digest in sources.items():
        path = layer / name
        require(path.resolve(strict=True) == path and path.is_file() and 0 < path.stat().st_size <= 16 << 20)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest)
        relative = "dxvk/" + name if path.name in ("d3d11.dll", "d3d10core.dll", "dxgi.dll") else name
        require(pins[str(guest.LIB / relative)] == lock["layer"][name]["installed"])


def main():
    archive, verb, *args = sys.argv
    root = Path.home() / ".local/share/Steam/compatibilitytools.d" / guest.TOOL
    if verb not in ("witness", "disarm"):
        with zipfile.ZipFile(archive) as z:
            entries = {name: z.read(name) for name in z.namelist()
                       if name not in ("__main__.py", beta.LOCK, "fxfg_compatible.py")}
        verify_retained(beta.sealed(), beta.contract(archive), root, entries)
    print(json.dumps(guest.main([verb, *args], root)))


if __name__ == "__main__":
    main()
