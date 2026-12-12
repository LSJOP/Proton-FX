"""Install the optional Steam entry into the same idle, managed Compatible slot.

Executed only from the App-verified dispatch.pyz. The transport pins the archive
before starting Python. The previous directory survives the single Linux exchange.
"""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import fxfg_guest_deploy as d

RECEIPT = ".proton-fx-compatible.json"
STOCK = {
    "run-proton-fx": "ed90633fc1233293d14468053c1297f3452a98e208b990956a2e77014330195e",
    "compatible_profile.py": "1582fbeb4840113f82d8ec242b72b2cfa74961da0959f1d50f79575b3161a891",
    "tool/proton": "4d8392f0ec4adebed83513589f4be30ad6a9c669230a94724a18dff0acdd203a",
    "tool/version": "3ed3f9d71963b5f7ab305e33a295b5415982593333d9f7703ed31a6d1d4eb02b",
}


def idle():
    for name in Path("/proc").glob("[0-9]*/comm"):
        try:
            if name.stat().st_uid == os.getuid():
                d.require(name.read_text().strip().lower() not in {
                    "reaper", "helldivers2.exe", "wineserver", "wine", "wine64", "proton", "run-proton-fx"})
        except (FileNotFoundError, ProcessLookupError):
            continue


def exchange(root, candidate):
    libc = ctypes.CDLL(None, use_errno=True)
    # RENAME_EXCHANGE with AT_FDCWD. Never fall back to two renames.
    if libc.renameat2(-100, os.fsencode(root), -100, os.fsencode(candidate), 2):
        raise OSError(ctypes.get_errno(), "Compatible exchange unavailable")


def install(root, state, upload, boot, digest, entries):
    d.check_boot(boot)
    d.require(root.resolve() == root and root.name == d.TOOL and root.stat().st_uid == os.getuid())
    original = d.read(root / RECEIPT, limit=8192)
    info = json.loads(original)
    d.require((info["schema"], info["version"], info["tool"]) == (2, "0.3.2", d.TOOL))
    pins = info["sha256"]
    for name, pin in STOCK.items():
        d.require(pins[name] == pin)
        d.read(root / name, pin, 2 << 20)
    for name in entries:
        if name != "run-proton-fx":
            d.require(not os.path.lexists(root / name) and name not in pins)
    d.check_tool(root, d.contract(upload, digest), None)
    idle()
    backup = Path(tempfile.mkdtemp(dir=state, prefix="fxfg-original-"))
    candidate = backup / d.TOOL
    # The original becomes the backup at exchange, so cleanup must never
    # recursively remove candidate after the system call, even on interruption.
    try:
        shutil.copytree(root, candidate, symlinks=True)
        for name, data in entries.items():
            path = candidate / name
            d.require(path.resolve() == path and path.parent == candidate)
            path.write_bytes(data)
            path.chmod(0o755 if name == "run-proton-fx" else 0o600)
            pins[name] = hashlib.sha256(data).hexdigest()
        d.atomic(candidate / RECEIPT, info)
        d.read(candidate / RECEIPT, limit=8192)
        _, data = d.variant(candidate, d.cache_dir(), digest, upload)
        d.check_boot(boot)
        d.require(root.resolve() == root and d.read(root / RECEIPT, limit=8192) == original)
        idle()
    except Exception:
        shutil.rmtree(backup)
        raise
    exchange(root, candidate)
    return dict(boot=boot, sha256=digest, files=data["files"])


def main():
    archive, verb, *args = sys.argv
    steam = Path.home() / ".local/share/Steam"
    root = steam / "compatibilitytools.d" / d.TOOL
    with zipfile.ZipFile(archive) as z:
        entries = {name: z.read(name) for name in z.namelist() if name != "__main__.py"}
    if verb != "prepare" or os.path.lexists(root / "fxfg_guest_deploy.py"):
        # Compare the installed entry to the signed archive, independently
        # of the local tool receipt. No imports from the installed directory.
        for name, data in entries.items():
            d.require(d.read(root / name, limit=2 << 20) == data)
        print(json.dumps(d.main([verb, *args], root)))
        return
    directory, boot, digest = args
    upload = d.private(Path(directory))
    d.require(upload.parent == d.runtime())
    state = steam / ("." + d.TOOL)
    d.require(state.resolve() == state)
    state.mkdir(mode=0o700, exist_ok=True)
    d.private(state)
    with d.locked():
        fd = os.open(state / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            print(json.dumps(install(root, state, upload, boot, digest, entries)))
        finally:
            os.close(fd)


if __name__ == "__main__":
    main()
