"""Build the experimental x86-64 DXMT payload with the pinned FX recipe."""

import argparse
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from assemble_compatible import check_machine, manifest
from build_native_dxmt import BUILD, ROOT, TOOLCHAIN, output, prepare_source, preflight
from protonfx_version import sha256


WORK = BUILD / "dxmt-compatible-terminal"
ARTIFACT = ROOT / ".local/artifacts/dxmt-compatible-terminal"
PATCH = ROOT / "patches/dxmt-command-buffer-terminal-status.patch"
PE_OUTPUT = WORK / "work/out/dxmt-pe"
BUILD_RECEIPT = WORK / "build-input.json"
DLL_EXPORTS = {
    "d3d11.dll": ("D3D11CreateDevice", "D3D11CreateDeviceAndSwapChain"),
    "d3d10core.dll": ("D3D10CoreCreateDevice",),
    "dxgi.dll": ("CreateDXGIFactory",),
    "winemetal.dll": ("MTLCommandBuffer_waitUntilCompleted", "MTLCommandBuffer_status"),
}


def build_key():
    components = json.loads((ROOT / "manifests/upstreams.json").read_text())["components"]
    fx = next(item for item in components if item["name"] == "FX Steam Launcher")
    dxmt = next(item for item in components if item["name"] == "FX-pinned DXMT")
    return {"fx": fx, "dxmt": dxmt, "patch_sha256": sha256(PATCH)}


def verify_pe(directory, readobj):
    """Verify the Wine loader contract and public entry points of every built DLL."""
    reports = {}
    for name, expected in DLL_EXPORTS.items():
        candidate = directory / name
        data = candidate.read_bytes()
        check_machine(data, 0x8664, name)
        if b"Wine builtin DLL" not in data[:128]:
            raise ValueError(f"Missing Wine builtin marker in {name}")
        report = output(str(readobj), "--file-headers", "--coff-imports", "--coff-exports", str(candidate))
        exports = set(re.findall(r"Export \{[^}]*?\bName: ([^\s}]+)", report))
        if not set(expected) <= exports:
            raise ValueError(f"Missing exports in {name}")
        reports[name] = report
    return reports


def stage(key, versions, stock_unixlib):
    readobj = WORK / "work/cache/toolchains" / TOOLCHAIN / "bin/llvm-readobj"
    reports = verify_pe(PE_OUTPUT, readobj)
    pe_hashes = {f"x86_64-windows/{name}": sha256(PE_OUTPUT / name) for name in reports}
    pe = ARTIFACT / "pe"
    (pe / "x86_64-windows").mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, report in reports.items():
        shutil.copy2(PE_OUTPUT / name, pe / "x86_64-windows" / name)
        (pe / f"{name}.txt").write_text(report + "\n")
    receipt = {"build": key, "host_tools": versions, "sha256": pe_hashes}
    write_receipt(pe, receipt)

    if stock_unixlib is not None:
        lock = manifest()["fx"]
        relative = "x86_64-unix/winemetal.so"
        expected = lock["dxmt_source_sha256"][relative]
        if key["fx"]["commit"] != lock["commit"] or sha256(stock_unixlib) != expected:
            raise ValueError("WineMetal Unix library does not match the locked FX payload")
        check_machine(stock_unixlib.read_bytes(), 62, relative)
        payload = ARTIFACT / "payload"
        (payload / "x86_64-unix").mkdir(mode=0o700, parents=True, exist_ok=True)
        (payload / "x86_64-windows").mkdir(mode=0o700, exist_ok=True)
        for path in pe_hashes:
            shutil.copy2(pe / path, payload / path)
        shutil.copy2(stock_unixlib, payload / relative)
        write_receipt(payload, {**receipt, "sha256": {**pe_hashes, relative: expected}})


def write_receipt(directory, receipt):
    (directory / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    files = sorted(path for path in directory.rglob("*") if path.is_file() and path.name != "SHA256SUMS")
    checksums = "".join(f"{sha256(path)}  {path.relative_to(directory).as_posix()}\n" for path in files)
    (directory / "SHA256SUMS").write_text(checksums)
    print(f"SHA-256 receipt: {directory / 'SHA256SUMS'}", flush=True)
    print(checksums, end="", flush=True)


def build(key, versions):
    source = prepare_source(key["fx"])
    revision = key["fx"]["commit"]
    project_patch = Path("host/dxmt/patches/9999-proton-fx-terminal-status.patch")
    fx_patches = set(output("git", "ls-tree", "-r", "--name-only", revision,
                            "host/dxmt/patches", cwd=source).splitlines())
    existing = {path.relative_to(WORK).as_posix() for path in (WORK / project_patch.parent).glob("*.patch")}
    if existing - fx_patches - {project_patch.as_posix()}:
        raise ValueError("DXMT build directory contains patches outside the FX recipe and the candidate")
    archive = subprocess.check_output(["git", "archive", revision, "host/dxmt"], cwd=source)
    subprocess.run(["tar", "-xf", "-"], cwd=WORK, input=archive, check=True)
    fx_pin = (WORK / "host/dxmt/pin.env").read_text()
    if f'DXMT_COMMIT={key["dxmt"]["commit"]}' not in fx_pin.splitlines():
        raise ValueError("FX recipe DXMT revision does not match the project lock")
    (WORK / project_patch).write_bytes(PATCH.read_bytes())
    with (WORK / "pe-terminal.log").open("wb") as logfile:
        subprocess.run(["bash", "host/dxmt/build.sh", "fetch", "pe"], cwd=WORK,
                       stdout=logfile, stderr=subprocess.STDOUT, check=True)
    stamp_build(key, versions)


def stamp_build(key, versions):
    hashes = {name: sha256(PE_OUTPUT / name) for name in DLL_EXPORTS}
    receipt = {"build": key, "host_tools": versions, "sha256": hashes}
    BUILD_RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-unixlib", type=Path, help="pair the PE set with a checksum-locked FX winemetal.so")
    args = parser.parse_args()
    try:
        key = build_key()
        WORK.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (WORK / "build.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            old = json.loads(BUILD_RECEIPT.read_text()) if BUILD_RECEIPT.is_file() else {}
            cached = old.get("build") == key and all(
                (PE_OUTPUT / name).is_file() and sha256(PE_OUTPUT / name) == old.get("sha256", {}).get(name)
                for name in DLL_EXPORTS
            )
            if cached:
                versions = old["host_tools"]
            else:
                errors, versions = preflight(pe_only=True)
                if errors:
                    parser.exit(1, "\n".join(errors) + "\n")
                build(key, versions)
            stage(key, versions, args.stock_unixlib)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Compatible DXMT build failed: {exc}\n")


if __name__ == "__main__":
    main()
