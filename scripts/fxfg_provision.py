"""Beta delivery adapter for the existing Compatible installer and FXFG entry.

The dispatch archive is authenticated before Python starts. Compatible inputs
are separately pinned. No installed scripts are imported during a repair.
"""
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

import fxfg_beta9_layer as retained
import fxfg_compatible as beta
import fxfg_entry as entry
import fxfg_guest_deploy as guest
from fxfg_guest_deploy import require

# Migration inputs only: old signed bytes can identify an existing install,
# never satisfy check_install() or obtain a ticket for this release.
BETA10_INVENTORY = "a09423f09e21e545a2a647f05ffa118d2412b3496938e331945678b13ac4f1da"
BETA10_WRAPPER = "33d47e84ebcf30c613bcd9814240dd11af7c6a951de4aa9412d91f2ecc3df5df"
HELPERS = {"__main__.py", beta.LOCK, "fxfg_compatible.py", "fxfg_entry.py",
           "fxfg_beta9_layer.py", "release.json"}


def verify_layer(layer):
    for name, digest in retained.SOURCES.items():
        path = layer / name
        require(path.resolve(strict=True) == path and path.is_file() and 0 < path.stat().st_size <= 16 << 20)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest)


def snapshot(root, lock):
    if not os.path.lexists(root):
        return None
    st = root.lstat()
    require(root.resolve() == root and root.is_dir() and st.st_uid == os.getuid())
    try:
        raw = guest.read(root / entry.RECEIPT, limit=8192)
        record = json.loads(raw)
    except (FileNotFoundError, json.JSONDecodeError, UnicodeError, guest.Refused):
        receipt = root / entry.RECEIPT
        if os.path.lexists(receipt):
            require(receipt.resolve() == receipt and receipt.is_file() and
                    receipt.stat().st_uid == os.getuid() and receipt.stat().st_size <= 8192)
        # Recover a lost receipt only for our own entry and Proton build.
        # Never infer ownership from the directory name alone.
        for name in ("tool/version", "tool/proton", "compatible_profile.py"):
            guest.read(root / name, entry.STOCK[name], 2 << 20)
        launcher = guest.read(root / "run-proton-fx", limit=2 << 20)
        with zipfile.ZipFile(sys.argv[0]) as z:
            require(launcher == z.read("run-proton-fx") or
                    hashlib.sha256(launcher).hexdigest() in {entry.STOCK["run-proton-fx"], BETA10_WRAPPER})
        return st.st_dev, st.st_ino, st.st_ctime_ns, None
    require(record["schema"] == 2 and record["tool"] == guest.TOOL)
    inventory = beta.inventory(record["sha256"])
    require((record["version"] == lock["version"] and inventory == lock["installedInventorySHA256"])
            or (record["version"] == "0.3.3-beta.1" and inventory == BETA10_INVENTORY)
            or (record["version"] == "0.3.2" and inventory in lock["baseInventorySHA256"].values()))
    return st.st_dev, st.st_ino, st.st_ctime_ns, raw


def check_install(layer, lock, root, entries):
    retained.verify_retained(layer, lock, root, entries)
    template = root / "tool/files/share/default_pfx/drive_c/windows/system32/winemetal.dll"
    require(template.resolve(strict=True) == root / guest.LIB / guest.PE / "winemetal.dll")
    for name in ("run-proton-fx", "tool/proton", "tool/files/bin/wine",
                 "tool/files/bin/wineserver", "rf-fex/usr/bin/FEX"):
        require(os.access(root / name, os.X_OK))


def checked_variant(root, cache, digest, upload=None):
    dest, data = guest.variant(root, cache, digest, upload)
    # The optional variant is a copy. Check every other pinned tool file
    # in it as well, independently of the two replaced Guest libraries.
    pins = json.loads(guest.read(root / entry.RECEIPT, limit=8192))["sha256"]
    replaced = {str(guest.LIB / "dxvk" / guest.DXMT), str(guest.LIB / guest.PULSE)}
    for name, pin in pins.items():
        if name.startswith("tool/") and name not in replaced:
            guest.read(dest / name, pin, 256 << 20)
    template = dest / "tool/files/share/default_pfx/drive_c/windows/system32/winemetal.dll"
    require(template.resolve(strict=True) == dest / guest.LIB / guest.PE / "winemetal.dll")
    return dest, data


def build_base(candidate, upload, release, layer):
    # Reuse the signed upstream 0.3.2 installer with its own JE, RF and layer
    # checks. Never execute a module from the existing installation or cache.
    raw = guest.read(upload / "Compatible/installer.tar.gz", release["installerSHA256"], 4 << 20)
    home = Path.home()
    archive = home / ".local/state/proton-fx/launcher-inbox" / release["archive"]
    rf = home / ".local/share/HD2FXLauncher/compatibility/FEX-RF"
    require(archive.resolve() == archive and rf.resolve() == rf)
    with tempfile.TemporaryDirectory(dir=candidate.parent) as temp:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
            require(all(m.isfile() or m.isdir() for m in tar.getmembers()))
            tar.extractall(temp, filter="data")
        installer, = Path(temp).iterdir()
        candidate.mkdir(mode=0o700)
        command = ("import sys; from pathlib import Path; sys.path.insert(0, str(Path.cwd())); "
                   "from assemble_compatible import assemble; assemble(*map(Path,sys.argv[1:]))")
        subprocess.run([sys.executable, "-I", "-B", "-c", command, candidate, archive, rf,
                        layer, installer / "ntdll.so"], cwd=installer, timeout=140, check=True)


def replace_checked(root, incoming, previous, verify):
    if previous is None:
        # RENAME_NOREPLACE protects an unexpected concurrent installation.
        if entry.ctypes.CDLL(None, use_errno=True).renameat2(
                -100, os.fsencode(incoming), -100, os.fsencode(root), 1):
            raise OSError(entry.ctypes.get_errno(), "Compatible registration failed")
    else:
        entry.exchange(root, incoming)
    try:
        verify()
    except BaseException:
        if previous is None:
            root.rename(incoming)
        else:
            entry.exchange(root, incoming)
        raise


def pending_wine():
    # Steam can probe several tools during a cold boot. A PID here can
    # authorize waiting for exit only, never installation under that PID.
    pending = None
    for name in Path("/proc").glob("[0-9]*/comm"):
        try:
            if name.stat().st_uid != os.getuid():
                continue
            comm = name.read_text().strip().lower()
            require(comm not in {"helldivers2.exe", "start_protected", "reaper", "proton",
                                 "run-proton-fx", "wineserver", "wineserver64"})
            if comm not in {"wine", "wine64"}:
                continue
            maps = (name.parent / "maps").read_text()
            if comm == "wine" and entry.unrelated_wine(maps):
                continue
            require("/ntdll.so" in maps and "/proton-fx/fxfg/" not in maps
                    and "helldivers2.exe" not in maps.lower() and "start_protected_game.exe" not in maps.lower())
            pending = int(name.parent.name)
        except (FileNotFoundError, ProcessLookupError):
            continue
    return pending


def prepare_idle():
    # Only preparation may wait. The check/arm fast paths and final
    # pre-exchange idle check remain immediate, including on a timeout.
    deadline = time.monotonic() + 45
    while True:
        # Recheck all processes after each exit. A different probe or
        # a game may have started while the installer was waiting.
        try:
            entry.idle()
            return
        except guest.Refused:
            pid = pending_wine()
            if pid is None:
                # The process may already have gone between the scans.
                entry.idle()
                return
        require(time.monotonic() < deadline and hasattr(os, "pidfd_open"))
        try:
            fd = os.pidfd_open(pid)
        except ProcessLookupError:
            continue
        try:
            events = select.poll()
            events.register(fd, select.POLLIN)
            remaining = int((deadline - time.monotonic()) * 1000)
            require(remaining > 0)
            ready = events.poll(remaining)
            require(any(f == fd and flags & select.POLLIN and not flags & (select.POLLERR | select.POLLNVAL)
                        for f, flags in ready))
        finally:
            os.close(fd)


def prepare(root, upload, boot, digest, lock, release, entries, layer):
    guest.check_boot(boot)
    require(guest.contract(upload, digest) == lock["guest"])
    verify_layer(layer)
    before = snapshot(root, lock)
    state = root.parent.parent / ("." + guest.TOOL)
    require(state.resolve() == state and root.parent.resolve() == root.parent)
    state.mkdir(mode=0o700, exist_ok=True, parents=True)
    guest.private(state)
    root.parent.mkdir(exist_ok=True)
    fd = os.open(state / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+b"), guest.locked():
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare_idle()
        guest.title_idle()
        require(snapshot(root, lock) == before)
        matched = False
        if before is not None and before[-1] is not None:
            try:
                check_install(layer, lock, root, entries)
                matched = True
            except (OSError, guest.Refused):
                pass
        backup = Path(tempfile.mkdtemp(dir=state, prefix="fxfg-original-"))
        candidate = backup / guest.TOOL
        cache = guest.cache_dir()
        saved = None
        committing = False
        prefix = None
        try:
            if matched:
                candidate = root
            else:
                renderer = guest.private(upload / "Compatible/renderer")
                # Validate both the source and the installed form of all five
                # renderer files before unpacking the much larger base.
                list(beta.renderer(renderer, lock))
                build_base(candidate, upload, release, layer)
                info = json.loads(guest.read(candidate / entry.RECEIPT, limit=8192))
                beta.assemble(candidate, info, lock, renderer)
                for name, data in entries.items():
                    path = candidate / name
                    require(path.resolve() == path and path.parent == candidate)
                    path.write_bytes(data)
                    path.chmod(0o755 if name == "run-proton-fx" else 0o600)
                    info["sha256"][name] = hashlib.sha256(data).hexdigest()
                guest.atomic(candidate / entry.RECEIPT, info)
                check_install(layer, lock, candidate, entries)
            dest = cache / (guest.source_id(candidate) + "-" + digest)
            if os.path.lexists(dest):
                guest.private(dest)
                try:
                    checked_variant(candidate, cache, digest)
                except (OSError, guest.Refused, ValueError, KeyError):
                    saved = Path(tempfile.mkdtemp(dir=cache, prefix="retained-")) / "variant"
                    dest.rename(saved)
            _, data = checked_variant(candidate, cache, digest, upload)

            def verify():
                nonlocal prefix
                guest.check_boot(boot)
                check_install(layer, lock, root, entries)
                checked_variant(root, cache, digest)
                # Last step inside the tool exchange. A failed Prefix check
                # restores its prior files, then replace_checked reverts root.
                prefix = guest.reconcile_prefix(root, root.parent.parent / guest.TITLE_DATA, repair=True)

            entry.idle()
            require(snapshot(root, lock) == before)
            guest.check_boot(boot)
            if matched:
                verify()
            else:
                committing = True
                replace_checked(root, candidate, before, verify)
        except BaseException:
            if saved is not None and saved.exists():
                if dest.exists():
                    dest.rename(saved.parent / "rejected")
                saved.rename(dest)
            # Once the exchange was attempted this may hold the original.
            if not committing:
                shutil.rmtree(backup)
            raise
        if not any(backup.iterdir()):
            backup.rmdir()
        return dict(boot=boot, sha256=digest, files=data["files"], prefix=prefix)


def main():
    archive, verb, *args = sys.argv
    root = Path.home() / ".local/share/Steam/compatibilitytools.d" / guest.TOOL
    if verb in ("witness", "disarm"):
        return guest.main([verb, *args], root)
    lock = beta.contract(archive)
    with zipfile.ZipFile(archive) as z:
        entries = {n: z.read(n) for n in z.namelist() if n not in HELPERS}
        release = json.loads(z.read("release.json"))
    layer = beta.sealed()
    if verb == "prepare":
        directory, boot, digest = args
        upload = guest.private(Path(directory))
        require(upload.parent == guest.runtime())
        return prepare(root, upload, boot, digest, lock, release, entries, layer)
    snapshot(root, lock)
    check_install(layer, lock, root, entries)
    require(verb in ("check", "arm"))
    guest.check_boot(args[0])
    require(guest.HEX.fullmatch(args[1]))
    with guest.locked():
        checked_variant(root, guest.cache_dir(), args[1])
        prefix = guest.reconcile_prefix(root, root.parent.parent / guest.TITLE_DATA)
    result = guest.main([verb, *args], root)
    return dict(result, prefix=prefix)


def dispatch():
    try:
        print(json.dumps(main()))
    except guest.PrefixError:
        # No exception paths or Guest metadata are copied to SSH output.
        sys.exit(73)


if __name__ == "__main__":
    dispatch()
