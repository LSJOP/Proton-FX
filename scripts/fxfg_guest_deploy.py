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
