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
import fxfg_compatible as beta

RECEIPT = ".proton-fx-compatible.json"
STOCK = {
    "run-proton-fx": "ed90633fc1233293d14468053c1297f3452a98e208b990956a2e77014330195e",
    "compatible_profile.py": "1582fbeb4840113f82d8ec242b72b2cfa74961da0959f1d50f79575b3161a891",
    "tool/proton": "4d8392f0ec4adebed83513589f4be30ad6a9c669230a94724a18dff0acdd203a",
    "tool/version": "3ed3f9d71963b5f7ab305e33a295b5415982593333d9f7703ed31a6d1d4eb02b",
}


def unrelated_wine(maps):
    # Steam probes sibling tools even while idle. Require both executable and
    # ntdll in the same sibling, and refuse mixed, deleted or unknown mappings.
    paths = {line.split(maxsplit=5)[5] for line in maps.splitlines() if len(line.split(maxsplit=5)) == 6}
    if any(d.TOOL in path or "/proton-fx/fxfg/" in path or path.endswith(" (deleted)") and
           "/lib/wine/" in path for path in paths):
        return False
    modules = {Path(path) for path in paths if path.endswith(("/ntdll.so", "/wine", "/wine64"))}
    if len(modules) != 2:
        return False
    wine = next((path for path in modules if path.name == "wine"), None)
    return bool(wine and wine.is_absolute() and wine.with_name("ntdll.so") in modules
                and wine.parts[-5:] == ("files", "lib", "wine", "x86_64-unix", "wine")
                and len(wine.parts) >= 8 and wine.parts[-7] == "compatibilitytools.d"
                and wine.resolve() == wine and wine.with_name("ntdll.so").resolve() == wine.with_name("ntdll.so"))


def idle():
    for name in Path("/proc").glob("[0-9]*/comm"):
        try:
            if name.stat().st_uid == os.getuid():
                comm = name.read_text().strip().lower()
                if comm == "wine" and unrelated_wine((name.parent / "maps").read_text()):
                    continue
                d.require(comm not in {
                    "reaper", "helldivers2.exe", "wineserver", "wine", "wine64", "proton", "run-proton-fx"})
        except (FileNotFoundError, ProcessLookupError):
            continue


def exchange(root, candidate):
    libc = ctypes.CDLL(None, use_errno=True)
    # RENAME_EXCHANGE with AT_FDCWD. Never fall back to two renames.
    if libc.renameat2(-100, os.fsencode(root), -100, os.fsencode(candidate), 2):
        raise OSError(ctypes.get_errno(), "Compatible exchange unavailable")


def install(root, state, upload, boot, digest, entries, lock):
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
    d.require(d.contract(upload, digest) == lock["guest"])
    layer = beta.sealed()
    beta.verify_base(root, pins, lock)
    idle()
    backup = Path(tempfile.mkdtemp(dir=state, prefix="fxfg-original-"))
    candidate = backup / d.TOOL
    # The original becomes the backup at exchange, so cleanup must never
    # recursively remove candidate after the system call, even on interruption.
    try:
        shutil.copytree(root, candidate, symlinks=True)
        beta.assemble(candidate, info, lock, layer)
        for name, data in entries.items():
            path = candidate / name
            d.require(path.resolve() == path and path.parent == candidate)
            path.write_bytes(data)
            path.chmod(0o755 if name == "run-proton-fx" else 0o600)
            pins[name] = hashlib.sha256(data).hexdigest()
        d.atomic(candidate / RECEIPT, info)
        beta.verify_active(candidate, entries, lock, layer)
        _, data = d.variant(candidate, d.cache_dir(), digest, upload)
        d.check_boot(boot)
        d.require(root.resolve() == root and d.read(root / RECEIPT, limit=8192) == original)
        beta.verify_base(root, json.loads(original)["sha256"], lock)
        idle()
    except Exception:
        shutil.rmtree(backup)
        raise
    # The retained original is addressed by its verified receipt, never a
    # caller-supplied path or the user's existing Stable rollback slot.
    exchange(root, candidate)
    return dict(boot=boot, sha256=digest, files=data["files"])


def main():
    archive, verb, *args = sys.argv
    steam = Path.home() / ".local/share/Steam"
    root = steam / "compatibilitytools.d" / d.TOOL
    lock = beta.contract(archive)
    with zipfile.ZipFile(archive) as z:
        entries = {name: z.read(name) for name in z.namelist() if name not in ("__main__.py", beta.LOCK, "fxfg_compatible.py")}
    if verb != "prepare" or os.path.lexists(root / "fxfg_guest_deploy.py"):
        # Compare the installed entry to the signed archive, independently
        # of the local tool receipt. No imports from the installed directory.
        if verb not in ("witness", "disarm"):
            beta.verify_active(root, entries, lock, beta.sealed())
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
            print(json.dumps(install(root, state, upload, boot, digest, entries, lock)))
        finally:
            os.close(fd)


if __name__ == "__main__":
    main()
