"""Select the HELLDIVERS 2 tool through the signed FX Steam VDF helper."""
import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile

from dev_steam import require_steam_stopped, steam_root
from manage_compatible import LAYER, check, signed_layer_payload
from assemble_compatible import TOOL_ID
from compatible_profile import HD2

JE = "proton-je-11.0-20261014-3-dxmt-local"
FX = LAYER / "usr/lib/steamac"


def helper():
    signed_layer_payload()
    for name in ("steam-compat-default", "steam_vdf.py"):
        path = FX / name
        if not path.is_file() or path.resolve() != path or path.stat().st_uid != 0 or path.stat().st_mode & 0o022:
            raise ValueError("FX Steam mapping helper is unavailable")
    sys.path.insert(0, str(FX))
    return runpy.run_path(str(FX / "steam-compat-default"))


def select(steam, tool=None):
    fx = helper()
    config = steam / "config/config.vdf"
    if config.resolve() != config or config.stat().st_nlink != 1:
        raise ValueError("Unexpected Steam configuration path")
    before = config.read_text()
    mapping = fx["mappings"](before).get(HD2)
    if not tool:
        return {"mapping": mapping}
    require_steam_stopped()
    target = steam / "compatibilitytools.d" / tool
    if target.resolve() != target:
        raise ValueError("Unexpected Steam tool path")
    if tool == TOOL_ID:
        check(target)
    elif not (target / "compatibilitytool.vdf").is_file() or not (target / "proton").is_file():
        raise ValueError("The original Proton-JE DXMT tool is unavailable")
    after = fx["set_mapping"](before, HD2, {"name": tool, "config": "", "priority": "250"})
    if after != before:
        with tempfile.NamedTemporaryFile(mode="w", dir=config.parent, delete=False) as staged:
            staged.write(after)
            os.fchmod(staged.fileno(), stat.S_IMODE(config.stat().st_mode))
        path = Path(staged.name)
        try:
            require_steam_stopped()
            if config.read_text() != before:
                raise ValueError("Steam configuration changed during the switch")
            path.replace(config)
        finally:
            path.unlink(missing_ok=True)
    return {"mapping": fx["mappings"](config.read_text()).get(HD2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot-id", required=True)
    parser.add_argument("--fx-guest", action="store_true", help="allow changes in the authenticated signed-layer FX Guest")
    parser.add_argument("--tool", choices=(JE, TOOL_ID))
    args = parser.parse_args()
    try:
        print(json.dumps(select(steam_root(args.boot_id, args.tool is not None, require_dev=not args.fx_guest), args.tool)))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Proton-FX Compatible: {error}\n")


if __name__ == "__main__":
    main()
