"""Download and verify the public Compatible installer using a pinned release signer."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen

from protonfx_version import sha256

RELEASES = "https://github.com/LSJOP/Proton-FX/releases"


def fetch(tag, signer, destination):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Expected an explicit Stable tag")
    if not destination.is_dir():
        raise ValueError("Destination must be an existing directory")
    name = f"proton-fx-{tag[1:]}-compatible-installer.tar.gz"
    with tempfile.TemporaryDirectory(dir=destination) as temporary:
        stage = Path(temporary)
        for asset in ("SHA256SUMS", "SHA256SUMS.sig", "build-manifest.json", name):
            with urlopen(f"{RELEASES}/download/{tag}/{asset}", timeout=45) as response:
                data = response.read(8 * 1024 * 1024 + 1)
            if len(data) > 8 * 1024 * 1024:
                raise ValueError(f"Release asset too large: {asset}")
            (stage / asset).write_bytes(data)
        sums = stage / "SHA256SUMS"
        with sums.open("rb") as checksums:
            subprocess.run(["ssh-keygen", "-Y", "verify", "-f", signer, "-I", "proton-fx",
                            "-n", "proton-fx-release", "-s", stage / "SHA256SUMS.sig"],
                           stdin=checksums, check=True)
        expected = {}
        for line in sums.read_text().splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9._-]+)", line)
            if not match or match[2] in expected:
                raise ValueError("Invalid signed checksum list")
            expected[match[2]] = match[1]
        for asset in ("build-manifest.json", name):
            if sha256(stage / asset) != expected.get(asset):
                raise ValueError(f"Release checksum mismatch: {asset}")
        manifest = json.loads((stage / "build-manifest.json").read_text())
        if (manifest.get("git_tag"), manifest.get("version"), manifest.get("route")) != (tag, tag[1:], "compatible"):
            raise ValueError("Release manifest identity mismatch")
        result = destination / name
        (stage / name).replace(result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--signer", required=True, type=Path, help="previously trusted allowed-signers file")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(fetch(args.tag, args.signer, args.out))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Proton-FX: {error}\n")


if __name__ == "__main__":
    main()
