"""Assemble the official FX payload from separately verified PE and ELF builds."""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from build_native_dxmt import BUILD, PAYLOAD, PE_TARGETS, ROOT, prepare_source


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_unique(root, name):
    matches = [path for path in root.rglob(name) if path.is_file() and not path.is_symlink()]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one artifact named {name} in {root}")
    return matches[0]


def assemble(pe, client, name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", name):
        raise ValueError("Output name must be a single directory name")
    artifacts = ROOT / ".local/artifacts"
    destination = artifacts / name
    manifest = json.loads((ROOT / "manifests/upstreams.json").read_text())
    fx = next(item for item in manifest["components"] if item["name"] == "FX Steam Launcher")

    pe_receipt = json.loads(find_unique(pe, "receipt.json").read_text())
    client_pin = find_unique(client, "fx-commit.txt").read_text().strip()
    if (
        pe_receipt["fx"]["commit"] != fx["commit"]
        or tuple(pe_receipt["targets"]) != PE_TARGETS
        or client_pin != fx["commit"]
    ):
        raise ValueError("Build artifacts do not match the pinned official FX inputs")
    client_checksums = find_unique(client, "SHA256SUMS").read_text()
    client_sums = re.findall(r"^([0-9a-f]{64}) [ *]winemetal\.so$", client_checksums, re.MULTILINE)
    if len(client_sums) != 1:
        raise ValueError("Expected exactly one WineMetal client checksum")

    sources = {}
    expected = {}
    for relative in PAYLOAD:
        filename = Path(relative).name
        is_pe = filename.endswith(".dll")
        path = find_unique(pe if is_pe else client, filename)
        digest = pe_receipt["sha256"][relative] if is_pe else client_sums[0]
        if sha256(path) != digest:
            raise ValueError(f"Build checksum mismatch for {relative}")
        sources[relative] = path
        expected[relative] = digest

    BUILD.mkdir(mode=0o700, parents=True, exist_ok=True)
    artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (BUILD / "native-dxmt.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        source = prepare_source(fx)
        with tempfile.TemporaryDirectory(dir=artifacts, prefix=".native-dxmt-") as temporary:
            staging = Path(temporary)
            pe_staging = staging / "pe"
            client_staging = staging / "client"
            pe_staging.mkdir()
            (client_staging / "aarch64-linux").mkdir(parents=True)
            for relative, path in sources.items():
                filename = path.name
                folder = pe_staging if filename.endswith(".dll") else client_staging / "aarch64-linux"
                shutil.copyfile(path, folder / filename)
            payload = staging / "payload"
            subprocess.run(
                ["make", "-C", str(source / "wmtr"), f"PAYLOAD={payload}", f"OUT={client_staging}",
                 f"DXMT_ARM64EC_PE={pe_staging}", "dxmt-payload-arm64ec"],
                check=True,
            )
            actual = {relative: sha256(payload / relative) for relative in PAYLOAD}
            if actual != expected:
                raise ValueError("Assembled payload checksums do not match the cloud builds")
            (payload / "SHA256SUMS").write_text(
                "".join(f"{digest}  {relative}\n" for relative, digest in sorted(actual.items()))
            )
            (payload / "receipt.json").write_text(
                json.dumps({"fx_commit": fx["commit"], "sha256": actual, "runtime_verified": False}, indent=2)
                + "\n"
            )
            payload.chmod(0o700)
            payload.rename(destination)
    print(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pe", type=Path, help="extracted private PE build artifact")
    parser.add_argument("client", type=Path, help="extracted private Linux ARM64 client artifact")
    parser.add_argument("name", help="new payload directory name within .local/artifacts")
    args = parser.parse_args()
    try:
        assemble(args.pe, args.client, args.name)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Native DXMT assembly failed: {exc}\n")


if __name__ == "__main__":
    main()
