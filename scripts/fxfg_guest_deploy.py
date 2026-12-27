"""Private Compatible variants and single-use Steam dispatch, per login and boot.

The App supplies the signed receipt digest via the verified Guest transport.
No process-local environment from that transport is required by Steam.
"""
from contextlib import contextmanager
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import tempfile
import time

from fxfg_guest_runtime_pair import VerifiedPairInput, _known_machine
from fxfg_guest_seqpacket import Refused

TOOL = "proton-fx-compatible-reclaim"
PE = "x86_64-windows/"
ELF = "x86_64-unix/"
DXMT = PE + "d3d11.dll"
PULSE = ELF + "winepulse.so"
WINDOW_PE = PE + "fxfg_window_v1.dll"
WINDOW_ELF = ELF + "fxfg_window_v1.so"
ROLES = {DXMT, PULSE, WINDOW_PE, WINDOW_ELF}
LIB = Path("tool/files/lib/wine")
HEX = re.compile("[a-f0-9]{64}")
BOOT = Path("/proc/sys/kernel/random/boot_id")


def require(condition):
    if not condition:
        raise Refused("incompatible or stale FXFG session")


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


def atomic(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(json.dumps(value, separators=(",", ":")).encode())
            out.flush()
            os.fsync(out.fileno())
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def check_boot(boot):
    require(BOOT.read_text().strip() == boot)


def contract(guest, digest):
    require(HEX.fullmatch(digest))
    data = json.loads(read(guest / "compatibility.json", digest))
    require((data["schema"], data["windowProtocol"], data["wineMetalSlots"], data["baseTool"])
            == (1, 1, 147, TOOL) and data["componentVersion"])
    files = data["files"]
    require(set(files) == ROLES and all(HEX.fullmatch(v) for v in files.values()))
    for role in ROLES:
        read(guest / role, files[role], 16 << 20)
    return data


def check_tool(base, data, files):
    metal = {PE + "winemetal.dll": data["wineMetalPESHA256"],
             ELF + "winemetal.so": data["wineMetalELFSHA256"]}
    for name, pin in metal.items():
        read(base / LIB / name, pin, 64 << 20)
    if files:
        for name, role in (("dxvk/" + DXMT, DXMT), (PULSE, PULSE)):
            read(base / LIB / name, files[role], 16 << 20)


# These are the installed (not raw layer) pins in the signed Compatible entry.
# Steam cannot take repair sources or hashes from a mutable local receipt.
RENDERER = {
    "winemetal.dll": "8ee1d518f69cc7430e23d3ff231b43914a50fbc45d1def8eee84b1fea17dad22",
    "winemetal.so": "4e89e2573e4dcdf2670019073bd2ada0866dc79e62a70a4383187f0b090f275e",
    "dxgi.dll": "b0a6d093be7fad35f4aa6ee2427386f5b02dce3ebc79e4a995d3dea7bb8d94d3",
    "d3d11.dll": "4ca25f2686cfd0f7726a45ad29d35c05f36b94e25e16180b90a86d089c608757",
    "d3d10core.dll": "3713a09bd43160c80260a4a0b4d204aae3d2d8ed798b23e6863260368d66c9ad",
}
FXFG_D3D11 = "258fc582d9ed31c609e692e1f1e7248d72eebc3b9181c81ea230f49bbfb28ff1"
PROTON = "4d8392f0ec4adebed83513589f4be30ad6a9c669230a94724a18dff0acdd203a"
SYSTEM32 = Path("pfx/drive_c/windows/system32")
TITLE_DATA = Path("steamapps/compatdata/553850-proton-fx-reclaim")


def renderer_files(root):
    files = {}
    for name, pin in RENDERER.items():
        folder = ELF if name.endswith(".so") else PE if name == "winemetal.dll" else "dxvk/" + PE
        content = read(root / LIB / folder / name, pin, 16 << 20)
        if name.endswith(".dll"):
            files[name] = content
    return files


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


def managed_metal_link(root, path):
    # Proton uses an absolute link into the current tool for Wine builtins.
    # Accept only that tool or its matching private variant, with exact bytes.
    target = Path(os.readlink(path))
    member = LIB / PE / "winemetal.dll"
    if target == root / member:
        return True  # renderer_files already checked the regular target
    cache = root.parent.parent.parent / "proton-fx/fxfg"
    if not target.is_absolute() or not target.is_relative_to(cache):
        return False
    leaf = target.relative_to(cache).parts[0] if target != cache else ""
    if not re.fullmatch("[a-f0-9]{64}-[a-f0-9]{64}", leaf) or target != cache / leaf / member:
        return False
    receipt = read(root / ".proton-fx-compatible.json", limit=8192)
    if leaf[:64] != hashlib.sha256(receipt).hexdigest():
        return False
    try:
        read(target, RENDERER["winemetal.dll"], 16 << 20)
        return True
    except (OSError, Refused):
        return False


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
            if stat.S_ISLNK(info.st_mode) and name == "winemetal.dll" and managed_metal_link(root, path):
                continue
            # Proton try_copy always adds S_IWGRP on the destination. Compare
            # it byte-for-byte; it is never a repair source or trust anchor.
            if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 16 << 20 and not info.st_mode & 0o002:
                with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
                    require(os.path.samestat(info, os.fstat(f.fileno())))
                    current = f.read((16 << 20) + 1)
                # Proton refreshes its DXVK set from the selected tool on
                # dispatch. Do not overwrite a valid last-used FXFG variant.
                if current == payload or (name == "d3d11.dll" and hashlib.sha256(current).hexdigest() == FXFG_D3D11):
                    continue
            require(os.fsencode("drive_c/windows/system32/" + name) in tracked)
        changes[path] = payload
    return changes


class PrefixError(Refused):
    """The title Prefix, not the authenticated source or VM boot, failed."""


def reconcile_prefix(root, data, repair=False, complete=False):
    # A renderer source mismatch must go through the signed tool repair
    # path, never be reported to the launcher as a title fault.
    sources = renderer_files(root)
    try:
        return _reconcile(root, data, sources, repair, complete)
    except (OSError, Refused, RuntimeError) as exc:
        raise PrefixError("Proton-FX title prefix unavailable") from exc


def _reconcile(root, data, sources, repair, complete):
    """Verify the title and undo all replacements on a failed final check."""
    if not title_directory(root, data):
        require(not complete)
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


def prepare_launch_prefix(root, data, initialize):
    # A Steam install verb, first launch or Proton version change may rebuild
    # pfx *after* provisioning. Use Proton's own setup before rechecking.
    proton = read(root / "tool/proton", PROTON, 2 << 20)
    want = re.search(rb"""(?m)^CURRENT_PREFIX_VERSION\s*=\s*["']([^"']+)["']""", proton)
    require(want is not None)
    version = data / "version"
    present = title_directory(root, data)
    # Before letting Proton create or upgrade its tree, reject metadata
    # pointing outside this managed Prefix, including broken links.
    for name in ("version", "tracked_files", "config_info", "pfx.lock"):
        item = data / name
        if os.path.lexists(item):
            info = item.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1)
    if (not present or not os.path.lexists(version)
            or read(version, limit=1024).strip() != want[1]):
        title_idle()
        renderer_files(root)
        initialize()
        require(read(version, limit=1024).strip() == want[1])
    reconcile_prefix(root, data, repair=True, complete=True)


def source_id(root):
    receipt = read(root / ".proton-fx-compatible.json", limit=1 << 20)
    obj = json.loads(receipt)
    require(obj["schema"] == 2 and obj["tool"] == TOOL)
    for path in ("tool/proton", "tool/version", "compatible_profile.py", "run-proton-fx", "fxfg_guest_deploy.py",
                 "fxfg_steam_session.py", "fxfg_guest_launch.py", "fxfg_guest_endpoint.py",
                 "fxfg_guest_runtime_pair.py", "fxfg_guest_seqpacket.py", "fxfg_guest_focus.py"):
        read(root / path, obj["sha256"][path], 2 << 20)
    return hashlib.sha256(receipt).hexdigest()


def variant(root, cache, digest, upload=None):
    require(root.resolve() == root and root.name == TOOL and HEX.fullmatch(digest))
    base = source_id(root)
    dest = cache / (base + "-" + digest)
    if not dest.exists() and upload is not None:
        data = contract(upload, digest)
        check_tool(root, data, None)
        with tempfile.TemporaryDirectory(dir=cache) as staging:
            candidate = Path(staging) / "new"
            candidate.mkdir(mode=0o700)
            guest = candidate / "Guest"
            for role in ROLES | {"compatibility.json"}:
                target = guest / role
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(upload / role, target)
                target.chmod(0o600)
            data = contract(guest, digest)
            # Copy only the tool, never a prefix, game or disk image. Keep the
            # Proton directory structure so its normal loader chooses both DLLs.
            shutil.copytree(root / "tool", candidate / "tool", symlinks=True)
            for name, role in (("dxvk/" + DXMT, DXMT), (PULSE, PULSE)):
                target = candidate / LIB / name
                require(target.resolve() == target and target.is_file())
                shutil.copyfile(guest / role, target)
            check_tool(candidate, data, data["files"])
            require(base == source_id(root))
            candidate.rename(dest)
    private(dest)
    data = contract(dest / "Guest", digest)
    check_tool(root, data, None)
    check_tool(dest, data, data["files"])
    require(read(root / "tool/proton", limit=2 << 20) == read(dest / "tool/proton", limit=2 << 20))
    return dest, data


def runtime():
    return private(Path("/run/user") / str(os.getuid()))


def cache_dir():
    path = Path.home() / ".local/share/proton-fx/fxfg"
    require(path.resolve() == path)
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return private(path)


@contextmanager
def locked():
    fd = os.open(runtime() / "fxfg-launch.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def report_path(epoch):
    require(HEX.fullmatch(epoch) and int(epoch, 16))
    return runtime() / ("fxfg-" + epoch[:32] + ".json")


def main(args, root=None):
    verb, *values = args
    root = root or Path(__file__).resolve().parent
    upload = None
    if verb == "prepare":
        upload = private(Path(values.pop(0)))
        require(upload.parent == runtime())
    boot, digest, *rest = values
    check_boot(boot)
    require(HEX.fullmatch(digest))
    if verb == "witness":
        epoch, = rest
        path = report_path(epoch)
        if not path.exists():
            return {}
        data = json.loads(read(path))
        if not data or not 0 <= time.monotonic() - data.pop("sample") < 1:
            return {}
        require(data["boot"] == boot and data["sha256"] == digest)
        return data
    ticket = runtime() / "fxfg-launch.json"
    with locked():
        if verb == "disarm":
            epoch, = rest
            if ticket.exists():
                old = json.loads(read(ticket))
                require((old["epoch"], old["sha256"], old["boot"]) == (epoch, digest, boot))
                ticket.unlink()
            return {}
        require(verb in ("check", "prepare", "arm"))
        _, data = variant(root, cache_dir(), digest, upload)
        check_boot(boot)
        result = dict(boot=boot, sha256=digest, files=data["files"])
        if verb == "arm":
            epoch, = rest
            atomic(report_path(epoch), {})
            atomic(ticket, dict(boot=boot, sha256=digest, epoch=epoch,
                                expires=time.monotonic() + 90))
        return result


class Session:
    drive = "Z"

    def __init__(self, ticket, root, data, dest, config):
        self.root = root
        self.data = data
        self.ticket = ticket
        self.dest = dest
        self.proton = dest / "tool/proton"
        self.config = config
        self.files = config["files"]
        self.path = report_path(ticket["epoch"])
        self.binding = self.current_binding()
        guest = dest / "Guest"
        self.pair = VerifiedPairInput(read(guest / WINDOW_PE, self.files[WINDOW_PE], 16 << 20),
                                      read(guest / WINDOW_ELF, self.files[WINDOW_ELF], 16 << 20),
                                      self.files[WINDOW_PE], self.files[WINDOW_ELF])
        require(_known_machine(self.pair))

    def current_binding(self):
        check_boot(self.ticket["boot"])
        return (self.ticket["boot"], self.ticket["epoch"], self.ticket["sha256"], os.getuid(),
                *(item.stat().st_ino for item in (self.root, self.data, self.dest, self.proton)))

    def verify_loaded(self, pid, companion):
        # The Steam container can rename a mount. Bind the actual device/inode
        # from maps to the bytes checked outside the process, never basename alone.
        paths = {
            "d3d11.dll": (self.files[DXMT], [self.data / "pfx/drive_c/windows/system32/d3d11.dll",
                                            self.dest / LIB / "dxvk" / DXMT]),
            "dxgi.dll": (RENDERER["dxgi.dll"], [self.data / SYSTEM32 / "dxgi.dll",
                                              self.dest / LIB / "dxvk" / PE / "dxgi.dll"]),
            "winepulse.so": (self.files[PULSE], [self.dest / LIB / PULSE]),
            "fxfg_window_v1.dll": (self.files[WINDOW_PE], [companion / "fxfg_window_v1.dll"]),
            "fxfg_window_v1.so": (self.files[WINDOW_ELF], [companion / "fxfg_window_v1.so"]),
            "winemetal.dll": (self.config["wineMetalPESHA256"], [self.dest / LIB / PE / "winemetal.dll",
                            self.data / "pfx/drive_c/windows/system32/winemetal.dll"]),
            "winemetal.so": (self.config["wineMetalELFSHA256"], [self.dest / LIB / ELF / "winemetal.so"]),
        }
        mapped = {name: set() for name in paths}
        with open(f"/proc/{pid}/maps") as maps:
            for line in maps:
                fields = line.rstrip().split(None, 5)
                if len(fields) != 6:
                    continue
                name = Path(fields[5].removesuffix(" (deleted)")).name.lower()
                if name in paths:
                    if fields[5].endswith(" (deleted)"):
                        return False
                    major, minor = fields[3].split(":")
                    mapped[name].add((os.makedev(int(major, 16), int(minor, 16)), int(fields[4])))
        for name, (pin, candidates) in paths.items():
            if len(mapped[name]) != 1:
                return False
            for path in candidates:
                if not path.is_file() or path.resolve() != path:
                    continue
                with path.open("rb") as f:
                    info = os.fstat(f.fileno())
                    if (info.st_dev, info.st_ino) not in mapped[name]:
                        continue
                    if (info.st_uid != os.getuid() or info.st_size > 64 << 20
                            or hashlib.sha256(f.read()).hexdigest() != pin):
                        return False
                    break
            else:
                return False
        return True

    def publish(self, event, focus):
        if event is None or focus is None:
            self.path.unlink(missing_ok=True)
            return
        require(event.kind == 72 and focus.xid == event.xid and focus.boot == self.ticket["boot"])
        message = struct.pack(">8sQQQ", b"FXFGW72\x01", event.hwnd, event.view, event.layer)
        tag = hmac.digest(bytes.fromhex(self.ticket["epoch"]), message, "sha256").hex()
        atomic(self.path, dict(schema=1, boot=focus.boot, sha256=self.ticket["sha256"],
                               pid=focus.linux_pid, start=focus.linux_start, xid=event.xid,
                               hwnd=event.hwnd, sequence=event.sequence, tag=tag, sample=time.monotonic()))


@contextmanager
def claim(root, data):
    path = runtime() / "fxfg-launch.json"
    if not path.exists():
        yield None
        return
    with locked():
        ticket = json.loads(read(path))
        path.unlink()
        check_boot(ticket["boot"])
        require(0 < ticket["expires"] - time.monotonic() <= 90)
        require(data.resolve() == data and data.name == "553850-proton-fx-reclaim")
        dest, config = variant(root, cache_dir(), ticket["sha256"])
        session = Session(ticket, root, data, dest, config)
        try:
            yield session
        finally:
            session.publish(None, None)


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:])))
    except (OSError, ValueError, KeyError, TypeError, IndexError, shutil.Error):
        sys.exit("FXFG Guest preparation unavailable")
