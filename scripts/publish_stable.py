"""Sign the Compatible installer, version manifest, and corresponding Wine source."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

from protonfx_version import ROOT, sha256, version


def main():
    tag = f"v{version()}"
    if tag != os.environ["GITHUB_REF_NAME"] or os.environ["GITHUB_REPOSITORY"] != "LSJOP/Proton-FX":
        raise ValueError("Unexpected release target")
    output = ROOT / ".local/artifacts/public-release"
    name = f"proton-fx-{version()}-compatible-installer"
    installer = output / f"{name}.tar.gz"
    manifest = output / "build-manifest.json"
    source = output / f"wine-source-{tag}.tar.gz"
    sums = output / "SHA256SUMS"
    signature = output / "SHA256SUMS.sig"
    with tarfile.open(installer) as package, package.extractfile(f"{name}/build-manifest.json") as receipt:
        manifest.write_bytes(receipt.read())
    signed = (installer, manifest, source)
    sums.write_text("".join(f"{sha256(path)}  {path.name}\n" for path in signed))
    with tempfile.TemporaryDirectory() as temporary:
        key = Path(temporary) / "ed25519"
        key.write_text(os.environ.pop("PROTONFX_RELEASE_KEY") + "\n")
        key.chmod(0o600)
        subprocess.run(["ssh-keygen", "-Y", "sign", "-f", key, "-n", "proton-fx-release",
                        sums], check=True)
    with sums.open("rb") as checksums:
        subprocess.run(["ssh-keygen", "-Y", "verify", "-f", ROOT / "manifests/release-signers",
                        "-I", "proton-fx", "-n", "proton-fx-release", "-s", signature],
                       stdin=checksums, check=True)
    assets = (*signed, sums, signature)
    subprocess.run(["gh", "release", "upload", tag, *assets], check=True)
    subprocess.run(["gh", "release", "delete-asset", tag, "stable-wine-build-input.tar.gz", "--yes"], check=True)
    subprocess.run(["gh", "release", "edit", tag, "--draft=false", "--latest",
                    "--title", f"Proton-FX Compatible {tag}", "--notes-file", ROOT / f"docs/releases/{tag}.md"],
                   check=True)
    with tempfile.TemporaryDirectory() as temporary:
        for asset in assets:
            destination = Path(temporary) / asset.name
            url = f"https://github.com/LSJOP/Proton-FX/releases/download/{tag}/{asset.name}"
            subprocess.run(["curl", "-fsSL", "--retry", "5", "--output", destination, url], check=True)
            if sha256(destination) != sha256(asset):
                raise ValueError(f"Published asset differs: {asset.name}")


if __name__ == "__main__":
    main()
