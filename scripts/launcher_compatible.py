"""Install the ordinary Compatible tool from the authenticated FX layer.

The launcher verifies the package bytes before importing any code. Only the
pinned Wine module is carried in addition to the installer sources. Steam and
its user data stay in place during an atomic tool exchange.
"""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import stat
import sys
import tempfile
import time

from assemble_compatible import TOOL_ID as TOOL, RECEIPT, assemble, manifest, verified
from manage_compatible import signed_layer_payload
from protonfx_version import version

BOOT = Path("/proc/sys/kernel/random/boot_id")
LIB = Path("tool/files/lib/wine")
PE = "x86_64-windows"
ELF = "x86_64-unix"
TITLE_DATA = Path("steamapps/compatdata/553850-proton-fx-reclaim")
SYSTEM32 = Path("pfx/drive_c/windows/system32")
# Only allow replacement of a recognized installation. Old digests can
# authorize a backup, never admission for launch.
CURRENT = "ae710046c699d4c791d053f77518f83782dfdd94dff0249fac1d02ed0d6553be"
PRIOR = {
    "0.3.2": "027d704e6e3565babaad3fc4bcb107c3d693efe03b148f6c74ea3cdcec714e4e",
    "0.3.3-beta.2": "c71b71be199674a306ecc1a97b8bacd436a7166eab8a95033bdbcbc4acb3fc79",
}


class Refused(ValueError):
    pass


def require(ok):
    if not ok:
        raise Refused("Compatible identity, integrity or ownership check failed")


def private(path):
    info = path.lstat()
    require(path.resolve() == path and stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.getuid() and not info.st_mode & 0o077)
    return path


def read(path, digest=None, limit=16384):
    info = path.lstat()
    require(path.resolve() == path and stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid() and not info.st_mode & 0o022
            and 0 < info.st_size <= limit)
    data = path.read_bytes()
    require(len(data) == info.st_size)
    if digest is not None:
        require(hashlib.sha256(data).hexdigest() == digest)
    return data


def unrelated_wine(maps):
    # Steam probes sibling tools even while idle. Require both executable and
    # ntdll in the same sibling, and refuse mixed, deleted or unknown mappings.
    paths = {line.split(maxsplit=5)[5] for line in maps.splitlines() if len(line.split(maxsplit=5)) == 6}
    if any(TOOL in path or (path.endswith(" (deleted)") and "/lib/wine/" in path) for path in paths):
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
                require(comm not in {
                    "reaper", "helldivers2.exe", "start_protected", "wineserver", "wineserver64",
                    "wine", "wine64", "proton", "run-proton-fx"})
        except (FileNotFoundError, ProcessLookupError):
            continue


def rename(root, candidate, flags):
    libc = ctypes.CDLL(None, use_errno=True)
    # Use RENAME_EXCHANGE (2) or RENAME_NOREPLACE (1) with AT_FDCWD.
    if libc.renameat2(-100, os.fsencode(root), -100, os.fsencode(candidate), flags):
        raise OSError(ctypes.get_errno(), "Compatible exchange unavailable")


def replace_checked(root, incoming, previous, verify):
    rename(incoming, root, 1 if previous is None else 2)
    try:
        verify()
    except BaseException:
        rename(root, incoming, 1 if previous is None else 2)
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
            if comm == "wine" and unrelated_wine(maps):
                continue
            require("/ntdll.so" in maps
                    and "helldivers2.exe" not in maps.lower() and "start_protected_game.exe" not in maps.lower())
            pending = int(name.parent.name)
        except (FileNotFoundError, ProcessLookupError):
            continue
    return pending


def prepare_idle():
    # Only preparation may wait. Checks and the final
    # pre-exchange idle check remain immediate, including on a timeout.
    deadline = time.monotonic() + 45
    while True:
        # Recheck all processes after each exit. A different probe or
        # a game may have started while the installer was waiting.
        try:
            idle()
            return
        except Refused:
            pid = pending_wine()
            if pid is None:
                # The process may already have gone between the scans.
                idle()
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


def title_directory(root, data):
    require(root.name == TOOL and root.parent.name == "compatibilitytools.d")
    require(data == root.parent.parent / TITLE_DATA and data.resolve() == data)
    for directory in (data, data / "pfx", data / "pfx/drive_c", data / "pfx/drive_c/windows", data / SYSTEM32):
        try:
            st = directory.lstat()
        except FileNotFoundError:
            return False
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() and not st.st_mode & 0o002)
    return True


def title_idle():
    # The launcher also checks the whole tool at install time. At Steam
    # dispatch the wrapper and reaper themselves are necessarily running.
    for name in Path("/proc").glob("[0-9]*/comm"):
        try:
            if name.stat().st_uid == os.getuid():
                require(name.read_bytes().strip().lower() not in {b"helldivers2.exe", b"start_protected"})
        except (FileNotFoundError, ProcessLookupError):
            continue


def prefix_repairs(root, data, sources):
    tracked = set(read(data / "tracked_files", limit=8 << 20).splitlines())
    # Only the known title's existing Proton system files are in scope.
    # A fresh Prefix must first be made by Proton itself, including its ledger.
    require({b"drive_c/windows/system32/dxgi.dll", b"drive_c/windows/system32/d3d11.dll"} <= tracked)
    changes = {}
    for name, payload in sources.items():
        path = data / SYSTEM32 / name
        if os.path.lexists(path):
            info = path.lstat()
            require(info.st_uid == os.getuid() and (stat.S_ISLNK(info.st_mode) or stat.S_ISREG(info.st_mode)))
            if stat.S_ISLNK(info.st_mode) and name == "winemetal.dll" and Path(os.readlink(path)) == root / LIB / PE / name:
                continue
            # Proton try_copy always adds S_IWGRP on the destination. Compare
            # it byte-for-byte; it is never a repair source or trust anchor.
            if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 16 << 20 and not info.st_mode & 0o002:
                with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
                    require(os.path.samestat(info, os.fstat(f.fileno())))
                    current = f.read((16 << 20) + 1)
                if current == payload:
                    continue
            require(os.fsencode("drive_c/windows/system32/" + name) in tracked or
                    (name == "winemetal.dll" and stat.S_ISLNK(info.st_mode) and
                     Path(os.readlink(path)).parts[-5:] == ("files", "lib", "wine", PE, name)))
        changes[path] = payload
    return changes


class PrefixError(Refused):
    """The title Prefix, not the authenticated source or VM boot, failed."""


def reconcile_prefix(root, data, sources, repair):
    # A renderer source mismatch must go through the signed tool repair
    # path, never be reported to the launcher as a title fault.
    try:
        return _reconcile(root, data, sources, repair)
    except (OSError, Refused, RuntimeError) as exc:
        raise PrefixError("Proton-FX title prefix unavailable") from exc


def _reconcile(root, data, sources, repair):
    """Verify the title and undo all replacements on a failed final check."""
    if not title_directory(root, data):
        return "pending"
    fd = os.open(data / "pfx.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(title_directory(root, data))
        changes = prefix_repairs(root, data, sources)
        if not changes:
            return "ready"
        require(repair)
        title_idle()
        parent = data / SYSTEM32
        # A retained leaf symlink is backed up as a link, never dereferenced.
        # New data comes only from the signed tool and is staged on this FS.
        staging = Path(tempfile.mkdtemp(dir=parent, prefix=".proton-fx-"))
        replaced = []
        try:
            for path, payload in changes.items():
                with (staging / path.name).open("xb") as out:
                    os.fchmod(out.fileno(), 0o600)
                    out.write(payload)
                    out.flush()
                    os.fsync(out.fileno())
                if os.path.lexists(path):
                    os.link(path, staging / (path.name + ".old"), follow_symlinks=False)
            require(title_directory(root, data) and changes == prefix_repairs(root, data, sources))
            title_idle()
            for path in changes:
                (staging / path.name).replace(path)
                replaced.append(path)
            require(title_directory(root, data) and not prefix_repairs(root, data, sources))
        except BaseException:
            # Do not remove the backups if a filesystem failure prevents undo.
            for path in reversed(replaced):
                old = staging / (path.name + ".old")
                if os.path.lexists(old):
                    old.replace(path)
                else:
                    path.unlink()
            shutil.rmtree(staging)
            raise
        shutil.rmtree(staging, ignore_errors=True)
        return "repaired"
    finally:
        os.close(fd)


def snapshot(root):
    if not os.path.lexists(root):
        return None
    st = root.lstat()
    require(root.resolve() == root and stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid())
    raw = read(root / RECEIPT, limit=16384)
    rec = json.loads(raw)
    require(rec.get("schema") == 2 and rec["tool"] == TOOL)
    pins = rec["sha256"]
    digest = hashlib.sha256(json.dumps(pins, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(digest == (CURRENT if rec["version"] == version() else PRIOR.get(rec["version"])))
    return st.st_dev, st.st_ino, st.st_ctime_ns, raw


def tool_files(root):
    before = snapshot(root)
    require(before is not None)
    rec = json.loads(before[-1])
    require(rec["version"] == version())
    sources = {}
    for name, digest in rec["sha256"].items():
        file = root / name
        if file.name in {"winemetal.dll", "dxgi.dll", "d3d11.dll", "d3d10core.dll"}:
            sources[file.name] = read(file, digest, 16 << 20)
        else:
            verified(file, digest)
    for name in ("run-proton-fx", "tool/proton", "tool/files/bin/wine",
                 "tool/files/bin/wineserver", "rf-fex/usr/bin/FEX"):
        require(os.access(root / name, os.X_OK))
    link = root / "tool/files/share/default_pfx/drive_c/windows/system32/winemetal.dll"
    require(link.resolve(strict=True) == root / LIB / PE / "winemetal.dll")
    require(snapshot(root) == before and len(sources) == 4)
    return sources


def install(steam, boot, layer, repair):
    root = steam / "compatibilitytools.d" / TOOL
    require(root.parent.resolve() == root.parent)

    def verify():
        require(BOOT.read_text().strip() == boot)
        return reconcile_prefix(root, steam / TITLE_DATA, tool_files(root), repair)

    before = snapshot(root)
    if not repair:
        return verify()
    state = steam / ("." + TOOL)
    state.mkdir(mode=0o700, exist_ok=True)
    private(state)
    root.parent.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(state / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "r+b"):
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.getuid())
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare_idle()
        require(snapshot(root) == before)
        if before is not None:
            try:
                sources = tool_files(root)
            except (OSError, ValueError):
                pass
            else:
                require(BOOT.read_text().strip() == boot)
                return reconcile_prefix(root, steam / TITLE_DATA, sources, True)
        backup = Path(tempfile.mkdtemp(dir=state, prefix="before-install-"))
        candidate = backup / TOOL
        exchanging = False
        result = None
        try:
            home = Path.home()
            archive = home / ".local/state/proton-fx/launcher-inbox" / manifest()["proton_je"]["archive_name"]
            rf = home / ".local/share/HD2FXLauncher/compatibility/FEX-RF"
            require(archive.resolve() == archive and rf.resolve() == rf)
            candidate.mkdir(mode=0o700)
            assemble(candidate, archive, rf, layer, Path(__file__).with_name("ntdll.so"))
            tool_files(candidate)
            idle()
            require(snapshot(root) == before and BOOT.read_text().strip() == boot)
            exchanging = True

            def committed():
                nonlocal result
                result = verify()

            replace_checked(root, candidate, before, committed)
            # Keep the prior installation in the standard rollback slot when
            # available. Never overwrite an existing rollback or the Prefix.
            if before is not None:
                try:
                    rename(candidate, state / "previous", 1)
                except OSError:
                    pass  # The private backup remains intact.
        finally:
            if not exchanging:
                shutil.rmtree(backup)
            elif not any(backup.iterdir()):
                backup.rmdir()
        return result


def main(action, boot):
    require(action in ("check", "prepare") and os.geteuid() != 0 and os.uname().machine == "aarch64")
    require(BOOT.read_text().strip() == boot)
    home = Path.home()
    steam = home / ".local/share/Steam"
    require(steam.resolve(strict=True) == steam and steam.stat().st_uid == os.getuid())
    layer = signed_layer_payload()
    for relative, digest in manifest()["fx"]["dxmt_source_sha256"].items():
        verified(layer / relative, digest)
    prefix = install(steam, boot, layer, action == "prepare")
    print(json.dumps(dict(boot=boot, inventory=CURRENT, prefix=prefix)))


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except PrefixError:
        sys.exit(73)
    except (ValueError, OSError, KeyError):
        sys.exit(72)
