"""DEV only. Reuse the immutable CI 49150399479 payload without extending release trust."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# The stock builder fixture tracks current sources. The historical DEV payload
# must still use only the dispatcher from CI 49150399479 at runtime.
ARCHIVE_DISPATCH = "f93e3538b147248ab9f1d2f7b31e562cc05016d65a26311b23de63fb7dc2ad6e"
PINS = {
    "libwmtr_host.dylib": "30fe4beff094ad22dc01c1989f0747183715e63ad6a9cb436cc98fe7238282d8",
    "FXFGInputs.metallib": "09056be707892289614c93bd2db6c39b39e0e14c18318319dcfd3fc5b9ab78b9",
    "Guest/dispatch.pyz": "a800aeb9c6da773be30bbe77865ce7fc7c1f4b11a48497f8009eb096f419e215",
    "Guest/compatibility.json": "97dc4a2f9bd665e806a42b3ce3ca3c3f1bbdb7c8f9a5e09e67196a68005d066a",
}
LOCK = json.loads((ROOT / "manifests/fxfg-compatible-beta1.json").read_text())
PINS.update({"Guest/" + name: pin for name, pin in LOCK["guest"]["files"].items()})


def verify(directory):
    for name, pin in PINS.items():
        if name == "Guest/dispatch.pyz":
            pin = ARCHIVE_DISPATCH
        path = directory / name
        if (path.resolve() != path or not path.is_file() or
                hashlib.sha256(path.read_bytes()).hexdigest() != pin):
            raise ValueError(f"Unverified Beta.8 input {name}")


def stage(source, destination):
    verify(source)
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
            candidate = Path(temp) / "payload"
            for name in PINS:
                (candidate / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name, candidate / name)
            verify(candidate)
            candidate.rename(destination)
    verify(destination)


if __name__ == "__main__":
    target = (ROOT / ".local").resolve(strict=True) / "artifacts/fxfg-beta9"
    if len(sys.argv) == 1:
        verify(target)
    elif len(sys.argv) == 2:
        stage(Path(sys.argv[1]).resolve(strict=True), target)
    else:
        sys.exit("usage: stage_beta9_fxfg.py [verified/payload]")
