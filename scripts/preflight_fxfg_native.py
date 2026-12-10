#!/usr/bin/env python3
"""Read-only preflight for a native WMTR override. Does not locate or open disks."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import plistlib
import re
import subprocess
import sys

PIN = "62e3371f3ae2aaa0af12dec304e5cc14e105c345"
REQUIREMENT = 'anchor apple generic and certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"'
DIGEST = re.compile(r"([a-f0-9]{64}) [ *]([A-Za-z0-9_.-]+)$")


def exact(path, directory=False):
    if path.resolve(strict=True) != path or not (path.is_dir() if directory else path.is_file()):
        raise ValueError(f"not an exact absolute trusted path: {path.name}")
    return path


def sha(path):
    with exact(path).open("rb") as f:
        result = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            result.update(chunk)
        return result.hexdigest()


def verified_manifest(folder):
    hashes = {}
    for line in exact(folder/"SHA256SUMS").read_text(encoding="ascii").splitlines():
        match = DIGEST.fullmatch(line)
        if not match:
            raise ValueError("invalid CI checksum entry")
        digest, name = match.groups()
        if name.startswith(".") or name in hashes or sha(folder/name) != digest:
            raise ValueError(f"duplicate, unsafe or mismatched CI entry: {name}")
        hashes[name] = digest
    if "libwmtr_host.dylib" not in hashes:
        raise ValueError("candidate binary was not covered by checksum")
    return hashes


def run(*args):
    p = subprocess.run(args, text=True, capture_output=True, check=True, timeout=20)
    return p.stdout.strip()


def preflight(bundle, artifact, commit):
    if platform.system() != "Darwin" or platform.machine() != "arm64" or int(platform.mac_ver()[0].split(".")[0]) < 26:
        raise ValueError("requires native ARM64/macOS 26 or newer")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("expected an immutable 40-character candidate commit")
    exact(bundle, True); exact(artifact, True)
    if (exact(artifact/"SOURCE-COMMIT").read_text().strip() != commit or
            exact(artifact/"FX-SOURCE").read_text().strip() != PIN):
        raise ValueError("CI candidate does not match requested commit/FX source")
    verified = verified_manifest(artifact)
    with exact(bundle/"Contents/Info.plist").open("rb") as f:
        if plistlib.load(f).get("CFBundleShortVersionString") != "1.10.1":
            raise ValueError("candidate is pinned to signed FX 1.10.1")
    worker = exact(bundle/"Contents/MacOS/steamac-vm")
    vendor = exact(bundle/"Contents/Frameworks/libwmtr_host.dylib")
    candidate = exact(artifact/"libwmtr_host.dylib")
    run("/usr/bin/codesign", "--verify", "--strict", "-R="+REQUIREMENT, str(bundle))
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle))
    for path in (vendor, candidate):
        run("/usr/bin/codesign", "--verify", "--strict", str(path))
        run("/usr/bin/lipo", "-verify_arch", "arm64", str(path))
    p = subprocess.run(("/usr/bin/pgrep", "-x", "steamac-vm"), text=True, capture_output=True, timeout=5)
    if p.returncode != 1 or p.stdout.strip() or p.stderr.strip():
        raise ValueError("FX is active or its process state could not be determined; do not start a competing worker")
    return {
        "commit": commit, "fx_source": PIN, "candidate_sha256": verified[candidate.name],
        "signed_stock_wmtr_sha256": sha(vendor), "vendor_env_value": str(vendor),
        "argv": [str(worker), "--wmtr-lib", str(candidate)],
        "status": "binary_preflight_only",
        "remaining": ["verify exact saved approved image and exclusive ownership",
                      "ensure no pending resize/recovery or active user gameplay",
                      "authorize and use only a private process-scoped control directory"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    ns = parser.parse_args()
    try:
        print(json.dumps(preflight(ns.app, ns.artifact, ns.commit), indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print(f"FXFG preflight refused: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
