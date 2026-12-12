"""Verify fixed, provenance-pinned FXFG Beta.1 Guest staging inputs offline."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import struct


MANIFEST = Path(__file__).resolve().parents[1] / "manifests/fxfg-beta1-guest-candidate.json"
MANIFEST_SHA256 = "1314dde8990f8087ca5174c732a1c6058d6b2c696e18aaa5e77dc65107898502"
FORMATS = {
    "wine-builtin-pe-x86_64",
    "native-pe-x86_64",
    "wine-unix-elf-x86_64",
}
GUEST_ROLES = {
    "dxmt-window-observer": ("x86_64-windows/d3d11.dll", "wine-builtin-pe-x86_64"),
    "wine-pulse": ("x86_64-unix/winepulse.so", "wine-unix-elf-x86_64"),
    "window-companion-pe": ("x86_64-windows/fxfg_devlayer_v1.dll", "native-pe-x86_64"),
    "window-companion-unixlib": ("x86_64-unix/fxfg_devlayer_v1.so", "wine-unix-elf-x86_64"),
}
REFERENCE_ROLES = {
    "x86_64PE": ("x86_64-windows/winemetal.dll", "wine-builtin-pe-x86_64"),
    "x86_64Unix": ("x86_64-unix/winemetal.so", "wine-unix-elf-x86_64"),
}


@dataclass(frozen=True)
class FilePin:
    path: str
    format: str
    size: int
    sha256: str


def strict_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate manifest key: " + key)
        data[key] = value
    return data


def pinned_manifest():
    raw = MANIFEST.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("manifest differs from the pinned reviewed candidate")
    data = json.loads(raw, object_pairs_hook=strict_object)
    selected = data["selectedCompatible"]
    reference = data["wineMetalReference"]
    if (type(data["schema"]) is not int or data["schema"] != 1
            or data["component"] != "fxfg-guest-companion"
            or data["componentVersion"] != "0.1.0-beta.1"
            or data["qualification"] != "offline-candidate-only"
            or selected["installedWineMetalPair"] != "held-unverified"
            or selected["productionWindowIdentity"] != "held-unverified"
            or reference["kind"] != "sealed-FX-layer-reference-only"
            or reference["wmtrABI"] != 1 or reference["wmtrSlots"] != 147):
        raise ValueError("candidate scope or compatibility gate changed")
    return data


def guest_pins(data):
    files = data["guestFiles"]
    if len(files) != len(GUEST_ROLES) or {item["role"] for item in files} != set(GUEST_ROLES):
        raise ValueError("guest payload roles not exact")
    result = []
    for row in files:
        relpath, kind = GUEST_ROLES[row["role"]]
        if (row["path"], row["format"]) != (relpath, kind):
            raise ValueError("unexpected candidate file destination")
        result.append(FilePin(relpath, kind, row["bytes"], row["sha256"]))
    return result


def reference_pins(data):
    reference = data["wineMetalReference"]
    result = []
    for key, (relpath, kind) in REFERENCE_ROLES.items():
        row = reference[key]
        if row["path"] != relpath:
            raise ValueError("unexpected reference file destination")
        result.append(FilePin(row["path"], kind, row["bytes"], row["sha256"]))
    return result


def matches_header(header, kind):
    if kind == "wine-unix-elf-x86_64":
        return (
            header[:7] == b"\x7fELF\x02\x01\x01" and len(header) >= 64
            and struct.unpack_from("<HHI", header, 16) == (3, 62, 1)
        )
    if kind not in FORMATS or len(header) < 64 or header[:2] != b"MZ":
        return False
    pe = struct.unpack_from("<I", header, 60)[0]
    if pe < 64 or pe+26 > len(header):
        return False
    machine = header[pe:pe+6] == b"PE\x00\x00\x64\x86"
    plus = header[pe+24:pe+26] == b"\x0b\x02"
    dll = bool(struct.unpack_from("<H", header, pe+22)[0] & 0x2000)
    builtin = b"Wine builtin DLL" in header[:128]
    return machine and dll and plus and (builtin == (kind == "wine-builtin-pe-x86_64"))


DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK


def verify_tree(root, pins, require_exact):
    # No recursive traversal or reads outside the explicitly bounded files.
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("candidate/reference root must be canonical")
    if len({pin.path for pin in pins}) != len(pins):
        raise ValueError("candidate/reference file pins must be unique")
    grouped = {}
    for pin in pins:
        parts = pin.path.split("/")
        if (
            len(parts) != 2 or parts[0] not in {"x86_64-windows", "x86_64-unix"}
            or not parts[1] or parts[1] in {".", ".."}
        ):
            raise ValueError("invalid candidate/reference path")
        grouped.setdefault(parts[0], {})[parts[1]] = pin
    root_fd = os.open(root, DIR)
    try:
        if require_exact and set(os.listdir(root_fd)) != set(grouped):
            raise ValueError("unexpected candidate directories or files")
        for directory, expected in grouped.items():
            fd = os.open(directory, DIR, dir_fd=root_fd)
            try:
                if require_exact and set(os.listdir(fd)) != set(expected):
                    raise ValueError("unexpected candidate payload file")
                for name, pin in sorted(expected.items()):
                    verify_pin(fd, name, pin)
            finally:
                os.close(fd)
    finally:
        os.close(root_fd)


def verify_pin(directory_fd, name, pin):
    fd = os.open(name, FILE, dir_fd=directory_fd)
    with os.fdopen(fd, "rb") as file:
        before = os.fstat(file.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 < pin.size <= 16 * 1024 * 1024 or before.st_size != pin.size):
            raise ValueError("file type, link count or size mismatch: " + pin.path)
        header = file.read(min(pin.size, 4096))
        if not matches_header(header, pin.format):
            raise ValueError("incorrect binary header: " + pin.path)
        digest = hashlib.sha256(header)
        remaining = pin.size - len(header)
        while remaining:
            block = file.read(min(remaining, 65536))
            if not block:
                raise ValueError("unexpected short read: " + pin.path)
            remaining -= len(block)
            digest.update(block)
        after = os.fstat(file.fileno())
        if (
            (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_nlink)
            != (before.st_size, before.st_mtime_ns, before.st_ctime_ns, before.st_nlink)
            or file.read(1) or digest.hexdigest() != pin.sha256
        ):
            raise ValueError("candidate/reference SHA-256 or identity mismatch: " + pin.path)


def verify(root, reference=None):
    data = pinned_manifest()
    pins = guest_pins(data)
    verify_tree(root, pins, require_exact=True)
    if reference is not None:
        verify_tree(reference, reference_pins(data), require_exact=False)
    return {
        "component": data["component"],
        "componentVersion": data["componentVersion"],
        "manifestSHA256": MANIFEST_SHA256,
        "verifiedCandidateFiles": len(pins),
        "sealedFXReferencePairVerified": reference is not None,
        "selectedCompatiblePairAttested": False,
        "productionWindowAttested": False,
        "mayInstallOrActivate": False,
        "qualification": data["qualification"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged_guest_root", type=Path)
    parser.add_argument("--fx-reference-root", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.staged_guest_root, args.fx_reference_root), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"FXFG Guest candidate refused: {exc}\n")


if __name__ == "__main__":
    main()
