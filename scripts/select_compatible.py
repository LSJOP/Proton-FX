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


def mapping_input(fx, text):
    # FX 1.14 passes the VDF parse result to both mapping helpers.
    if not callable(fx.get("mappings")):
        raise ValueError("Unsupported FX Steam mapping helper")
    if callable(fx.get("set_mapping")):
        return text
    if not all(callable(fx.get(k)) for k in ("vdf_entries", "edit_mappings")):
        raise ValueError("Unsupported FX Steam mapping helper")
    return fx["vdf_entries"](text)


def read_mappings(fx, text):
    parsed = mapping_input(fx, text)
    return fx["mappings"](parsed)


def select_mapping(fx, text, tool):
    parsed = mapping_input(fx, text)
    current = fx["mappings"](parsed)
    fields = {"name": tool, "config": "", "priority": "250"}
    if callable(fx.get("set_mapping")):
        updated = fx["set_mapping"](text, HD2, fields)
    else:
        present = HD2 in current
        if present:
            previous = current[HD2]
            if not isinstance(previous, dict) or not isinstance(previous.get("name"), str):
                raise ValueError("Unrecognized Steam compatibility mapping")
            # edit_mappings only needs the new name. Preserve Steam's priority,
            # config, other fields, other games and the user's wildcard mapping.
            fields = {**previous, "name": tool}
            if fields == previous:
                return text
        updated = fx["edit_mappings"](text, parsed, set(),
                                      {HD2: tool} if present else {}, {} if present else {HD2: tool})
    if read_mappings(fx, updated) != {**current, HD2: fields}:
        raise ValueError("FX changed an unexpected Steam compatibility mapping")
    return updated


def select(steam, tool=None):
    fx = helper()
    config = steam / "config/config.vdf"
    if config.resolve() != config or config.stat().st_nlink != 1:
        raise ValueError("Unexpected Steam configuration path")
    before = config.read_text()
    if not tool:
        return {"mapping": read_mappings(fx, before).get(HD2)}
    require_steam_stopped()
    target = steam / "compatibilitytools.d" / tool
    if target.resolve() != target:
        raise ValueError("Unexpected Steam tool path")
    if tool == TOOL_ID:
        check(target)
    elif not (target / "compatibilitytool.vdf").is_file() or not (target / "proton").is_file():
        raise ValueError("The original Proton-JE DXMT tool is unavailable")
    after = select_mapping(fx, before, tool)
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
    return {"mapping": read_mappings(fx, config.read_text()).get(HD2)}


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
