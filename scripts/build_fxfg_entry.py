"""Make the deterministic optional Guest dispatcher for the signed inventory."""
from pathlib import Path
import json
import zipfile
from assemble_compatible import FXFG_MODULES


def build(target, *, beta9=False, release=False):
    base = Path(__file__).resolve().parent
    if beta9 and release:
        raise ValueError("Conflicting dispatch profiles")
    with zipfile.ZipFile(target, "x") as z:
        z.writestr(zipfile.ZipInfo("fxfg-compatible-beta1.json"),
                   (base.parent / "manifests/fxfg-compatible-beta1.json").read_bytes())
        for name in ("fxfg_compatible.py", "__main__.py", "run-proton-fx", *(m + ".py" for m in FXFG_MODULES)):
            entry = "fxfg_beta9_layer.py" if beta9 else "fxfg_entry.py"
            if release:
                entry = "fxfg_provision.py"
            source = base / (entry if name == "__main__.py" else name)
            z.writestr(zipfile.ZipInfo(name), source.read_bytes())
        if release:
            for name in ("fxfg_entry.py", "fxfg_beta9_layer.py"):
                z.writestr(zipfile.ZipInfo(name), (base / name).read_bytes())
            lock = json.loads((base.parent / "manifests/fxfg-release.json").read_bytes())
            params = {k: lock[k] for k in ("installerSHA256", "archive")}
            z.writestr(zipfile.ZipInfo("release.json"), json.dumps(params, sort_keys=True).encode())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--beta9-dev", action="store_true")
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    build(args.target, beta9=args.beta9_dev, release=args.release)
