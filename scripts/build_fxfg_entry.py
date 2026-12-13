"""Make the deterministic optional Guest dispatcher for the signed inventory."""
from pathlib import Path
import sys
import zipfile
from assemble_compatible import FXFG_MODULES


def build(target, *, beta9=False):
    base = Path(__file__).resolve().parent
    with zipfile.ZipFile(target, "x") as z:
        z.writestr(zipfile.ZipInfo("fxfg-compatible-beta1.json"),
                   (base.parent / "manifests/fxfg-compatible-beta1.json").read_bytes())
        for name in ("fxfg_compatible.py", "__main__.py", "run-proton-fx", *(m + ".py" for m in FXFG_MODULES)):
            entry = "fxfg_beta9_layer.py" if beta9 else "fxfg_entry.py"
            source = base / (entry if name == "__main__.py" else name)
            z.writestr(zipfile.ZipInfo(name), source.read_bytes())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--beta9-dev", action="store_true")
    args = parser.parse_args()
    build(args.target, beta9=args.beta9_dev)
