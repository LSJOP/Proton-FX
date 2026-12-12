"""Manage an offline, inert FXFG Guest staging variant, never a Steam tool."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import stat

import verify_fxfg_guest_candidate as pins


OWNER = b"FXFG-GUEST-OFFLINE-STAGING-v1\n"
ALLOWED = {"owner", "lock", "state.json", ".state.pending", "candidate", ".candidate.pending"}
SCOPE_RE = re.compile(r"fxfg-guest-stage\.[A-Za-z0-9_-]{6,64}")
WRITE = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC


def check_root_path(root, exists):
    if (not root.is_absolute() or not SCOPE_RE.fullmatch(root.name)
            or root.resolve(strict=exists) != root
            or any(s.casefold() in {"steam", "steamapps", "compatibilitytools.d", "compatdata", "fx"}
                   for s in root.parts)):
        raise ValueError("not a dedicated offline variant root")


def init(root):
    check_root_path(root, exists=False)
    root.mkdir(mode=0o700)
    fd = os.open(root, pins.DIR)
    try:
        put_file(fd, "owner", OWNER)
        put_file(fd, "lock", b"")
        put_file(fd, "state.json", state_bytes(False))
        os.fsync(fd)
    finally:
        os.close(fd)


def put_file(directory, name, data):
    with os.fdopen(os.open(name, WRITE, 0o600, dir_fd=directory), "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def state_bytes(staged):
    return (json.dumps({"schema": 1, "stagedManifestSHA256": pins.MANIFEST_SHA256 if staged else None},
                       sort_keys=True, separators=(",", ":")) + "\n").encode()


def private_file(directory, name, flags=pins.FILE):
    fd = os.open(name, flags, dir_fd=directory)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
        os.close(fd)
        raise ValueError("unexpected private metadata: " + name)
    return fd


def read_private(directory, name, limit=512):
    with os.fdopen(private_file(directory, name), "rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ValueError("oversized private metadata: " + name)
    return data


def read_state(fd):
    raw = read_private(fd, "state.json")
    if raw == state_bytes(True):
        return True
    if raw == state_bytes(False):
        return False
    raise ValueError("unrecognized staging state")


@contextmanager
def locked(root):
    check_root_path(root, exists=True)
    rfd = os.open(root, pins.DIR)
    try:
        info = os.fstat(rfd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError("offline staging root is not private and owned")
        with os.fdopen(private_file(rfd, "lock", os.O_RDWR | pins.FILE), "rb") as lease:
            fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            if not {"owner", "lock", "state.json"} <= set(os.listdir(rfd)) <= ALLOWED:
                raise ValueError("unknown or active variant state")
            if read_private(rfd, "owner") != OWNER or os.fstat(lease.fileno()).st_size != 0:
                raise ValueError("unrecognized offline variant owner")
            yield rfd
    finally:
        os.close(rfd)


def put_state(fd, staged):
    put_file(fd, ".state.pending", state_bytes(staged))
    os.replace(".state.pending", "state.json", src_dir_fd=fd, dst_dir_fd=fd)
    os.fsync(fd)


def state_of_payload(root, fd, guest_pins):
    selected = read_state(fd)
    present = "candidate" in os.listdir(fd)
    if selected and not present:
        raise ValueError("staged selection is missing its exact payload")
    if present:
        pins.verify_tree(root / "candidate", guest_pins, require_exact=True)
    return selected, present


def copy_payload(source, rfd, guest_pins):
    source_fd = os.open(source, pins.DIR)
    try:
        os.mkdir(".candidate.pending", mode=0o700, dir_fd=rfd)
        dst = os.open(".candidate.pending", pins.DIR, dir_fd=rfd)
        try:
            for directory in sorted({p.path.split("/")[0] for p in guest_pins}):
                os.mkdir(directory, mode=0o700, dir_fd=dst)
                dst_dir = os.open(directory, pins.DIR, dir_fd=dst)
                try:
                    src_dir = os.open(directory, pins.DIR, dir_fd=source_fd)
                    try:
                        for pin in guest_pins:
                            folder, name = pin.path.split("/")
                            if folder == directory:
                                copy_file(src_dir, dst_dir, name, pin)
                    finally:
                        os.close(src_dir)
                    os.fsync(dst_dir)
                finally:
                    os.close(dst_dir)
            os.fsync(dst)
        finally:
            os.close(dst)
    finally:
        os.close(source_fd)


def copy_file(src, dst, name, pin):
    with os.fdopen(os.open(name, pins.FILE, dir_fd=src), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != pin.size:
            raise ValueError("source no longer matches verified payload")
        with os.fdopen(os.open(name, WRITE, 0o600, dir_fd=dst), "wb") as target:
            remaining = pin.size
            while remaining:
                data = source.read(min(remaining, 65536))
                if not data:
                    raise ValueError("source shortened while copying")
                target.write(data)
                remaining -= len(data)
            if source.read(1):
                raise ValueError("source extended while copying")
            target.flush()
            os.fsync(target.fileno())


def discard_pending(fd, guest_pins):
    # Validate the entire pending tree before unlinking anything. Incomplete
    # data from an interrupted write is allowed, never unknown names/links.
    by_dir = {}
    for pin in guest_pins:
        directory, name = pin.path.split("/")
        by_dir.setdefault(directory, {})[name] = pin.size
    if ".candidate.pending" in os.listdir(fd):
        pending = os.open(".candidate.pending", pins.DIR, dir_fd=fd)
        opened = {}
        verified_names = {}
        try:
            info = os.fstat(pending)
            entries = set(os.listdir(pending))
            if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700 or not entries <= set(by_dir):
                raise ValueError("unknown interrupted staging directory")
            for directory in sorted(entries):
                child = os.open(directory, pins.DIR, dir_fd=pending)
                opened[directory] = child
                info = os.fstat(child)
                names = set(os.listdir(child))
                if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700 or not names <= set(by_dir[directory]):
                    raise ValueError("unknown interrupted staging file")
                for name in names:
                    check_pending_file(child, name, by_dir[directory][name])
                verified_names[directory] = names
            for directory, child in opened.items():
                if set(os.listdir(child)) != verified_names[directory]:
                    raise ValueError("interrupted staging tree changed during verification")
            for directory, child in opened.items():
                for name in sorted(verified_names[directory]):
                    os.unlink(name, dir_fd=child)
                os.rmdir(directory, dir_fd=pending)
        finally:
            for child in opened.values():
                os.close(child)
            os.close(pending)
        os.rmdir(".candidate.pending", dir_fd=fd)
    if ".state.pending" in os.listdir(fd):
        os.unlink(".state.pending", dir_fd=fd)
    os.fsync(fd)


def check_pending_file(fd, name, max_size):
    payload = private_file(fd, name)
    try:
        if os.fstat(payload).st_size > max_size:
            raise ValueError("unknown oversized interrupted staging file")
    finally:
        os.close(payload)


def operate(verb, root, source=None, selected_snapshot=None):
    data = pins.pinned_manifest()
    guest_pins = pins.guest_pins(data)
    if verb == "init":
        init(root)
        return result("initialized", False)
    with locked(root) as fd:
        selected, present = state_of_payload(root, fd, guest_pins)
        pending = {".candidate.pending", ".state.pending"} & set(os.listdir(fd))
        if pending and verb != "recover":
            raise ValueError("interrupted staging requires explicit recovery")
        if verb == "recover":
            if ".state.pending" in pending:
                pending_state = read_private(fd, ".state.pending")
                if not (state_bytes(True).startswith(pending_state) or state_bytes(False).startswith(pending_state)):
                    raise ValueError("unknown interrupted state metadata")
            discard_pending(fd, guest_pins)
            return result("recovered", selected)
        if verb == "rollback":
            if selected:
                put_state(fd, False)
            return result("rolled-back", False)
        if verb == "stage":
            if source is None or selected_snapshot is None:
                raise ValueError("verified external candidate and selected WineMetal snapshot required")
            for parent in (source.resolve(strict=True), selected_snapshot.resolve(strict=True)):
                if parent == root or parent.is_relative_to(root) or root.is_relative_to(parent):
                    raise ValueError("staging inputs must be separate from the owned variant")
            pins.verify_tree(source, guest_pins, require_exact=True)
            pins.verify_tree(selected_snapshot, pins.reference_pins(data), require_exact=True)
            if not present:
                copy_payload(source, fd, guest_pins)
                pins.verify_tree(root / ".candidate.pending", guest_pins, require_exact=True)
                os.rename(".candidate.pending", "candidate", src_dir_fd=fd, dst_dir_fd=fd)
                os.fsync(fd)
            if not selected:
                put_state(fd, True)
            return result("reused" if present else "staged", True)
        raise ValueError("unknown offline operation")


def result(action, staged):
    return {
        "offlineAction": action,
        "staticCandidateSelected": staged,
        "mayInstallOrActivate": False,
        "selectedCompatiblePairAttested": False,
        "productionWindowAttested": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "stage", "recover", "rollback"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--candidate-source", type=Path)
    parser.add_argument("--selected-winemetal-snapshot", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(operate(args.action, args.root, args.candidate_source, args.selected_winemetal_snapshot), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"FXFG offline variant refused: {exc}\n")


if __name__ == "__main__":
    main()
