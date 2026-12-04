"""Stage an unregistered DEV renderer candidate from a verified Compatible tool."""

import argparse
import json
from pathlib import Path
import shutil
import tempfile

from assemble_compatible import (
    DXVK, MODULE, RECEIPT, WINE, check_machine, copy_component,
    manifest, stage_native_dxmt, verified,
)
from manage_compatible import check
from protonfx_version import ROOT, sha256


NATIVE_DLLS = ("d3d11.dll", "d3d10core.dll", "dxgi.dll")
UNIX_METAL = "x86_64-unix/winemetal.so"
PE_METAL = "x86_64-windows/winemetal.dll"
RF_REBUILT = (
    "FEXCompatTool", "VERSIONS.txt", "usr/bin/FEX", "usr/bin/FEXGetConfig",
    "usr/bin/FEXServer", "usr/bin/FEXServerManager",
)
RF_PATCHES = (
    "fex-syscall-l1.patch", "fex-syscall-l1-trap-flag.patch",
    "fex-shufps-single-source.patch", "fex-vshufps-identity.patch",
)


def stage_rf(work, artifact, checksum_sha, lock):
    checksums = verified(artifact / "SHA256SUMS", checksum_sha).read_text()
    entries = {}
    for line in checksums.splitlines():
        digest, relative = line.split("  ", 1)
        if relative in entries:
            raise ValueError(f"Repeated RF checksum entry: {relative}")
        entries[relative] = digest
    provenance = verified(artifact / "source.txt", entries["source.txt"]).read_text().splitlines()
    if f"Base commit {lock['source_family']}" not in provenance:
        raise ValueError("RF candidate has a different source base")
    for name in RF_PATCHES:
        patch = f"patches/{name}"
        if f"{sha256(ROOT / patch)}  {patch}" not in provenance:
            raise ValueError(f"RF candidate needs the current patch: {name}")

    updated = {}
    for relative in RF_REBUILT:
        target = f"rf-fex/{relative}"
        source = verified(artifact / target, entries[target])
        if relative != "VERSIONS.txt":
            check_machine(source.read_bytes(), 183, relative)
        copy_component(source, work / target, lock["files"][relative][1])
        updated[target] = entries[target]
    return updated


def stage(base, destination, dxmt, dxmt_receipt_sha, wmtr=None, rf=None):
    lock = manifest()
    receipt = check(base)
    module = f"tool/{MODULE}"
    if receipt["sha256"].get(module) != lock["wine"]["tested_ntdll_sha256"]:
        raise ValueError("Base tool does not use the locked Wine module")
    path = verified(dxmt / "receipt.json", dxmt_receipt_sha)
    candidate = json.loads(path.read_text())
    if candidate["build"]["fx"]["commit"] != lock["fx"]["commit"]:
        raise ValueError("DXMT payload uses a different FX base")
    stock = lock["fx"]["dxmt_source_sha256"][UNIX_METAL]
    verified(dxmt / UNIX_METAL, stock)
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
        raise ValueError("Candidate requires a new path in an existing directory")
    if destination.is_relative_to(base):
        raise ValueError("Candidate path must be outside the base tool")

    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".candidate-") as directory:
        work = Path(directory) / "tool"
        shutil.copytree(base, work, symlinks=True)
        updated = {}

        for name in NATIVE_DLLS:
            relative = f"x86_64-windows/{name}"
            source = verified(dxmt / relative, candidate["sha256"][relative])
            output = f"tool/{DXVK}/{name}"
            stage_native_dxmt(source.read_bytes(), work / output)
            updated[output] = sha256(work / output)

        source = verified(dxmt / PE_METAL, candidate["sha256"][PE_METAL])
        check_machine(source.read_bytes(), 0x8664, PE_METAL)
        output = f"tool/{WINE}/{PE_METAL}"
        copy_component(source, work / output, 0o644)
        updated[output] = sha256(work / output)

        if wmtr:
            library, digest = wmtr
            source = verified(library, digest)
            check_machine(source.read_bytes(), 62, UNIX_METAL)
            output = f"tool/{WINE}/{UNIX_METAL}"
            copy_component(source, work / output, 0o755)
            updated[output] = sha256(work / output)

        if rf:
            updated.update(stage_rf(work, *rf, lock["fex"]))
            receipt["rf_candidate_checksums_sha256"] = rf[1]

        receipt["sha256"].update(updated)
        receipt["renderer_candidate"] = {"dxmt_receipt_sha256": dxmt_receipt_sha, "wmtr_sha256": wmtr[1] if wmtr else stock}
        (work / RECEIPT).write_text(json.dumps(receipt, indent=2) + "\n")
        check(work)
        work.rename(destination)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--dxmt", required=True, type=Path)
    parser.add_argument("--dxmt-receipt-sha256", required=True)
    parser.add_argument("--wmtr", nargs=2, metavar=("LIBRARY", "SHA256"))
    parser.add_argument("--rf", nargs=2, metavar=("ARTIFACT", "SHA256SUMS_SHA256"))
    args = parser.parse_args()
    try:
        wmtr = (Path(args.wmtr[0]).absolute(), args.wmtr[1]) if args.wmtr else None
        rf = (Path(args.rf[0]).absolute(), args.rf[1]) if args.rf else None
        receipt = stage(args.base.absolute(), args.destination.absolute(), args.dxmt.absolute(),
                        args.dxmt_receipt_sha256, wmtr, rf)
        print(json.dumps(receipt, indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Compatible candidate: {error}\n")


if __name__ == "__main__":
    main()
