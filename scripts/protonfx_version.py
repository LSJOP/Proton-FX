"""Read the project version and stamp internal build artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = Path(__file__).with_name("VERSION")
IDENT = r"(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = re.compile(
    rf"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
    rf"(?:-{IDENT}(?:\.{IDENT})*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
ROUTES = {
    "compatible": ("proton-fx-compatible-reclaim", "Compatible"),
    "native": ("proton_fx_native_experimental", "Native Experimental"),
}


def version():
    source = VERSION_FILE if VERSION_FILE.is_file() else ROOT / "VERSION"
    value = source.read_text().strip()
    if not SEMVER.fullmatch(value):
        raise ValueError(f"Invalid Proton-FX SemVer: {value}")
    return value


def tool_label(route):
    if route == "compatible":
        return f"Proton-FX Compatible v{version()}"
    return f"Proton-FX {version()} ({ROUTES[route][1]})"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def label_registration(manifest, route):
    if manifest.resolve() != manifest or not manifest.is_file():
        raise ValueError("Expected a private Steam registration file")
    text = manifest.read_text()
    if f'"{ROUTES[route][0]}"' not in text:
        raise ValueError("The Steam compatibility tool ID is invalid")
    label = re.compile(r'(^[ \t]*"display_name"[ \t]+)"[^"\n]+"', re.MULTILINE)
    result, count = label.subn(lambda match: f'{match[1]}"{tool_label(route)}"', text)
    if count != 1:
        raise ValueError("Expected exactly one Steam compatibility-tool display name")
    if result == text:
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=manifest.parent, delete=False) as staged:
        staged.write(result)
    path = Path(staged.name)
    try:
        path.chmod(manifest.stat().st_mode & 0o777)
        path.replace(manifest)
    finally:
        path.unlink(missing_ok=True)


def stamp(output, route, artifact_ref=None):
    output.mkdir(parents=True, exist_ok=True)
    upstreams = {
        name: json.loads((ROOT / "manifests" / f"{name}.json").read_text())
        for name in ("upstreams", "compatible")
    }
    record = {
        "version": version(),
        "git_tag": f"v{version()}",
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "route": route,
        "tools": {
            key: {"id": value[0], "display_name": tool_label(key)}
            for key, value in ROUTES.items()
        },
        "upstream_artifact": artifact_ref,
        "components": upstreams,
    }
    (output / "build-manifest.json").write_text(json.dumps(record, indent=2) + "\n")
    (output / "VERSION").write_text(version() + "\n")
    checksums = output / "SHA256SUMS"
    files = sorted(path for path in output.rglob("*") if path.is_file() and path != checksums)
    checksums.write_text("".join(f"{sha256(path)}  {path.relative_to(output).as_posix()}\n" for path in files))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--stamp", type=Path)
    parser.add_argument("--route", choices=(*ROUTES, "project"), default="project")
    parser.add_argument("--artifact-ref")
    args = parser.parse_args()
    if args.version:
        print(version())
    if args.stamp is not None:
        stamp(args.stamp, args.route, args.artifact_ref)
    if not args.version and args.stamp is None:
        parser.error("Use --version or --stamp")


if __name__ == "__main__":
    main()
