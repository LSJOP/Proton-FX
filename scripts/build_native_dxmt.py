"""Build the official FX ARM64X DXMT and AArch64 WineMetal payload in BUILD."""

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".local" / "build"
PE_TARGETS = ("fetch", "pe-arm64ec")
TARGETS = (*PE_TARGETS, "client-arm64", "payload-arm64ec")
TOOLCHAIN = "llvm-mingw-20260908-ucrt-macos-universal"
PAYLOAD = {
    "aarch64-windows/d3d11.dll": ("D3D11CreateDevice", "D3D11CreateDeviceAndSwapChain"),
    "aarch64-windows/d3d10core.dll": ("D3D10CoreCreateDevice",),
    "aarch64-windows/dxgi.dll": ("CreateDXGIFactory",),
    "aarch64-windows/winemetal.dll": (),
    "aarch64-unix/winemetal.so": ("__wine_unix_call_funcs", "wmtr_debug_ping"),
}


def output(*argv, cwd=None):
    return subprocess.check_output(argv, cwd=cwd, text=True, stderr=subprocess.STDOUT).strip()


def preflight(pe_only=False):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        return ["Official PE target requires native Apple Silicon macOS."], {}
    errors = []
    versions = {}
    probes = (
        ("memory pressure", ("sysctl", "-n", "kern.memorystatus_vm_pressure_level")),
        ("Xcode", ("xcodebuild", "-version")),
        ("Metal", ("xcrun", "-sdk", "macosx", "-f", "metal")),
        ("Rosetta", ("arch", "-x86_64", "/usr/bin/true")),
        ("Homebrew", ("brew", "--version")),
        ("make", ("make", "--version")),
    )
    if not pe_only:
        probes += (("Docker", ("docker", "info", "--format",
                              "{{.OSType}} {{.Architecture}} {{.ServerVersion}}")),)
    for name, command in probes:
        try:
            versions[name] = output(*command) or "available"
        except (OSError, subprocess.CalledProcessError):
            errors.append(f"{name} unavailable")
    if versions.get("memory pressure") != "1":
        errors.append(f"host memory pressure is {versions.get('memory pressure', 'unknown')}")
    if "Docker" in versions and not versions["Docker"].startswith(("linux aarch64 ", "linux arm64 ")):
        errors.append("Docker server must provide a native Linux ARM64 runtime")
    if "Homebrew" in versions:
        for dep in ("meson", "ninja", "cmake", "pkgconf", "zstd"):
            try:
                versions[dep] = output("brew", "list", "--versions", dep)
            except subprocess.CalledProcessError:
                errors.append(f"Homebrew dependency missing: {dep}")
    versions["free_disk_bytes"] = shutil.disk_usage(ROOT).free
    return errors, versions


def prepare_source(component):
    commit = component["commit"]
    source = BUILD / f"fx-{commit}"
    if not source.exists():
        source.mkdir(mode=0o700)
        subprocess.run(["git", "init", "-q"], cwd=source, check=True)
        subprocess.run(["git", "remote", "add", "origin", component["url"]], cwd=source, check=True)
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=source, text=True, capture_output=True
    )
    if head.returncode:
        subprocess.run(
            ["git", "fetch", "--no-tags", "--depth=1", "origin", commit], cwd=source, check=True
        )
        subprocess.run(["git", "checkout", "--detach", commit], cwd=source, check=True)
    if output("git", "rev-parse", "HEAD", cwd=source) != commit:
        raise ValueError("BUILD source does not match the FX commit lock")
    if output("git", "status", "--porcelain", "--untracked-files=no", cwd=source):
        raise ValueError("BUILD source has tracked modifications")
    if (source / "wmtr/local.mk").exists():
        raise ValueError("BUILD source contains a local WMTR build override")
    return source


def inspect_payload(source, report, pe_only=False):
    tool = source / "work/cache/toolchains" / TOOLCHAIN / "bin/llvm-readobj"
    payload = source / ("work/out/dxmt-arm64ec" if pe_only else "work/out/dxmt")
    hashes = {}
    for relative, symbols in PAYLOAD.items():
        if pe_only and not relative.endswith(".dll"):
            continue
        binary = payload / relative
        data = binary.read_bytes()
        if binary.suffix == ".dll":
            details = output(str(tool), "--file-headers", "--coff-load-config",
                             "--coff-imports", "--coff-exports", "--dyn-relocations", str(binary))
            exports = set(re.findall(r"Export \{[^}]*?\bName: ([^\s}]+)", details))
            valid = (
                re.search(r"Machine: IMAGE_FILE_MACHINE_ARM64(?:EC|X)?\b", details)
                and "CHPEMetadata [" in details
                and "Arm64X [" in details
                and "Wine builtin DLL" in data[:128].decode("ascii", errors="ignore")
            )
        else:
            details = output(str(tool), "--file-headers", "--needed-libs",
                             "--dyn-symbols", "--version-info", str(binary))
            exports = {
                match.group(1)
                for match in re.finditer(r"Symbol \{[^}]*?\bName: ([^\s}]+)([^}]*)", details)
                if not re.search(r"Section: Undefined\b", match.group(2))
            }
            valid = (
                "Machine: EM_AARCH64" in details
                and "Type: SharedObject" in details
                and "GLIBC_ABI_" not in details
                and not re.search(r"GLIBC_(?!2\.(?:[0-9]|[12][0-9]|3[01])\b)[0-9]", details)
            )
        (report / f"{binary.name}.txt").write_text(details + "\n")
        if not valid or not set(symbols) <= exports:
            raise ValueError(f"payload ABI evidence failed for {relative}")
        hashes[relative] = hashlib.sha256(data).hexdigest()
    return hashes


def build(versions, pe_only=False):
    targets = PE_TARGETS if pe_only else TARGETS
    BUILD.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (BUILD / "native-dxmt.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = json.loads((ROOT / "manifests/upstreams.json").read_text())
        component = next(item for item in manifest["components"] if item["name"] == "FX Steam Launcher")
        source = prepare_source(component)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        report = BUILD / "native-dxmt-runs" / stamp
        report.mkdir(mode=0o700, parents=True)
        print(f"BUILD log and inspection reports: {report}", flush=True)
        with (report / "build.log").open("wb") as log:
            subprocess.run(
                ["bash", "host/dxmt/build.sh", *targets], cwd=source,
                env={**os.environ, "JOBS": "2", "DXMT_PREBUILT_METAL": ""},
                stdout=log, stderr=subprocess.STDOUT, check=True,
            )
        hashes = inspect_payload(source, report, pe_only)
        receipt = {
            "fx": component, "targets": targets, "host_tools": versions,
            "sha256": hashes, "payload_relative_to_source": "work/out/dxmt-arm64ec" if pe_only else "work/out/dxmt",
            "runtime_verified": False,
        }
        (report / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true", help="check local tools without fetching or building")
    parser.add_argument("--pe-only", action="store_true", help="build and inspect only the ARM64X PE components")
    args = parser.parse_args()
    try:
        errors, versions = preflight(args.pe_only)
        print(json.dumps(versions, indent=2))
        if errors:
            parser.exit(1, "\n".join(errors) + "\n")
        if not args.preflight:
            build(versions, args.pe_only)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Native DXMT BUILD failed: {exc}\n")


if __name__ == "__main__":
    main()
