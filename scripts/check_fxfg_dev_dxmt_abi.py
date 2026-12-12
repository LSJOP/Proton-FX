"""Check offline DXMT witness ABI against exact signed-vendor reference reports."""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


DEV_PATH = r"C:\fxfg-dev-pair-qa\fxfg_devlayer_v1.dll"
REQUIRED = {"D3D11CreateDevice", "D3D11CreateDeviceAndSwapChain"}


def exports(report):
    result = {}
    for block in re.findall(r"Export \{([^}]+)\}", report):
        name = re.search(r"(?m)^\s*Name: ([^\s]+)$", block)
        ordinal = re.search(r"(?m)^\s*Ordinal: (\d+)$", block)
        rva = re.search(r"(?m)^\s*RVA: (0x[0-9A-Fa-f]+)$", block)
        if ordinal is None or rva is None:
            raise ValueError("malformed PE export row")
        if name is None and int(rva[1], 16) == 0:
            continue
        index = int(ordinal[1])
        if index in result or int(rva[1], 16) == 0:
            raise ValueError("malformed PE export ordinal")
        result[index] = name[1] if name else None
    return result


def winemetal_imports(report):
    modules = [
        block for block in re.findall(r"Import \{([^}]+)\}", report)
        if re.search(r"(?im)^\s*Name: winemetal\.dll$", block)
    ]
    if len(modules) != 1:
        raise ValueError("missing or duplicated WineMetal provider")
    rows = re.findall(r"(?m)^\s*Symbol: ([^\s]+) \([0-9]+\)$", modules[0])
    if not rows or len(set(rows)) != len(rows) or len(rows) != modules[0].count("Symbol:"):
        raise ValueError("invalid or unnamed WineMetal import")
    return set(rows)


def verify(blob, candidate, stock, vendor, elf, mode="dev"):
    if blob[:2] != b"MZ" or len(blob) < 128:
        raise ValueError("candidate is not a PE DLL")
    if mode == "session-native":
        if blob[64:80] != bytes(16) or b"Wine builtin DLL" in blob[:128]:
            raise ValueError("candidate must be normalized to the native Compatible delivery form")
    elif b"Wine builtin DLL" not in blob[:128]:
        raise ValueError("candidate is not a Wine builtin DLL")
    offset = struct.unpack_from("<I", blob, 60)[0]
    if (blob[offset:offset+6] != b"PE\x00\x00\x64\x86"
            or "TimeDateStamp: 1970-01-01 00:00:00 (0x0)" not in candidate):
        raise ValueError("candidate machine or timestamp not expected")
    if mode == "dev":
        if blob.count(DEV_PATH.encode("utf-16le")) != 1:
            raise ValueError("candidate must pin one DEV companion path")
    elif mode in {"session", "session-native"}:
        hints = ("FXFG_WINDOW_DOS_DRIVE_V1", "FXFG_WINDOW_SESSION_V1", "FXFG_WINDOW_UID_V1")
        if DEV_PATH.encode("utf-16le") in blob or not all(x.encode("utf-16le") in blob for x in hints):
            raise ValueError("session candidate must use all scoped inputs and no DEV path")
    else:
        raise ValueError("unknown witness mode")
    for report in (stock, vendor):
        if "IMAGE_FILE_MACHINE_AMD64" not in report:
            raise ValueError("signed-vendor PE architecture mismatch")
    if ("Advanced Micro Devices X86-64" not in elf
            or not re.search(r"\b1176 OBJECT\s+GLOBAL\s+DEFAULT\s+\d+ __wine_unix_call_funcs$", elf, re.M)):
        raise ValueError("signed FX WineMetal client table is not x86-64 ABI 1/147")
    candidate_exports = exports(candidate)
    if candidate_exports != exports(stock) or not REQUIRED <= set(candidate_exports.values()):
        raise ValueError("DXMT public export/ordinal contract differs from signed FX stock")
    needed = winemetal_imports(candidate)
    missing = needed - set(exports(vendor).values())
    if missing:
        raise ValueError(f"WineMetal provider missing named imports: {sorted(missing)}")
    return {
        "scope": f"{mode} build and static ABI only; not production, installed identity or real-game proof",
        "candidate_sha256": hashlib.sha256(blob).hexdigest(),
        "candidate_public_exports": len(candidate_exports),
        "candidate_winemetal_imports_satisfied": len(needed),
        "vendor_client_table_slots": 147,
    }


def main():
    blob_path, evidence_dir = map(Path, sys.argv[1:3])
    mode = sys.argv[3] if len(sys.argv) == 4 else "dev"
    names = ("candidate.abi", "vendor-d3d11.abi", "vendor-winemetal.abi", "vendor-winemetal-unix.abi")
    print(json.dumps(verify(blob_path.read_bytes(), *((evidence_dir / name).read_text() for name in names), mode=mode), indent=2))


if __name__ == "__main__":
    main()
