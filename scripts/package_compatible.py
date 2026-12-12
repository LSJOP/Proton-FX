"""Package the standalone installer and validated Wine module for internal use."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

from assemble_compatible import FXFG_MODULES
from protonfx_version import ROOT, sha256, stamp, version


def package(artifact, license_file, output, expected_tag, repository):
    tag = f"v{version()}"
    if tag != expected_tag:
        raise ValueError(f"Version file identifies {tag}, expected {expected_tag}")
    lock_path = ROOT / "manifests/compatible.json"
    wine = json.loads(lock_path.read_text())["wine"]
    module = artifact / wine.get("build_artifact_path", "patched/ntdll.so")
    if sha256(module) != wine["tested_ntdll_sha256"]:
        raise ValueError("Wine module differs from the verified component lock")
    provenance = artifact / "source.txt"
    if not re.search(rf"\b{re.escape(wine['commit'])}\b", provenance.read_text()):
        raise ValueError("Wine source receipt differs from the verified component lock")
    if "GNU LESSER GENERAL PUBLIC LICENSE" not in license_file.read_text():
        raise ValueError("Wine license text is missing")

    patches = [ROOT / spec["file"] for spec in wine["patches"]]
    for patch, spec in zip(patches, wine["patches"]):
        if sha256(patch) != spec["sha256"]:
            raise ValueError(f"Patch differs from the component lock: {patch.name}")

    output.mkdir(parents=True, exist_ok=True)
    name = f"proton-fx-{version()}-compatible-installer"
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        work = Path(temporary)
        bundle = work / name
        bundle.mkdir()
        assets = [
            ROOT / "LICENSE",
            ROOT / "THIRD_PARTY_NOTICES.md",
            lock_path,
            module,
            ROOT / "scripts/run-proton-fx",
            *patches,
            *(ROOT / f"scripts/{script}.py" for script in
              (*FXFG_MODULES, "assemble_compatible", "compatible_profile", "dev_steam", "manage_compatible",
               "manage_native_overlay", "protonfx_version", "select_compatible", "fetch_stable")),
        ]
        for source in assets:
            shutil.copy2(source, bundle / source.name)
        shutil.copyfile(provenance, bundle / "wine-source.txt")
        shutil.copyfile(license_file, bundle / "Wine-COPYING.LIB")
        stamp(bundle, "compatible", f"https://github.com/{repository}/actions/runs/{wine['build_run']}")

        archive = work / f"{name}.tar.gz"
        with tarfile.open(archive, "w:gz") as destination:
            destination.add(bundle, arcname=name)
        with tarfile.open(archive) as packaged:
            for path in bundle.iterdir():
                with packaged.extractfile(f"{name}/{path.name}") as member:
                    if member.read() != path.read_bytes():
                        raise ValueError(f"Packaged file differs: {path.name}")
        checksum = work / f"{archive.name}.sha256"
        checksum.write_text(f"{sha256(archive)}  {archive.name}\n")
        archive.replace(output / archive.name)
        checksum.replace(output / checksum.name)
    return output / archive.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--wine-license", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--repository", default="LSJOP/Proton-FX")
    args = parser.parse_args()
    try:
        print(package(args.artifact, args.wine_license, args.out, args.tag, args.repository))
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        parser.exit(1, f"Compatible package: {exc}\n")


if __name__ == "__main__":
    main()
