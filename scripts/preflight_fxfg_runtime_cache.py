#!/usr/bin/env python3
"""Read-only cache preflight for the offline DEV FXFG transport canary."""

import argparse
import json
import os
from pathlib import Path
import stat
import sys


def exact(path, kind):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError(f"{kind} must be an existing canonical absolute path")
    return path.stat()


def cache_preflight(depot, source, variable_dir):
    if os.geteuid() == 0:
        raise ValueError("run as the bound unprivileged DEV account")
    for part, label in ((depot, "Runtime depot"), (source, "Runtime source"),
                        (variable_dir, "Runtime variable directory")):
        if not stat.S_ISDIR(exact(part, label).st_mode):
            raise ValueError(f"{label} is not a directory")
    if variable_dir != depot / "var":
        raise ValueError("require the installed depot's existing var directory")
    if not source.is_relative_to(depot) or source == depot or source.is_relative_to(variable_dir):
        raise ValueError("Runtime source must be inside its audited depot, outside var")
    wrapper = depot / "pressure-vessel/bin/pressure-vessel-wrap"
    if not stat.S_ISREG(exact(wrapper, "pressure-vessel-wrap").st_mode) or not os.access(wrapper, os.X_OK):
        raise ValueError("require the installed pressure-vessel-wrap executable")
    vstat = variable_dir.stat()
    if vstat.st_uid != os.geteuid() or vstat.st_mode & 0o022 or not os.access(variable_dir, os.W_OK | os.X_OK):
        raise ValueError("Runtime var must be writable only by its DEV owner")
    if vstat.st_dev != source.stat().st_dev:
        raise ValueError("Runtime var and source are on different filesystems")
    return {
        "status": "cache_metadata_only",
        "wrapper": str(wrapper),
        "variable_dir_option": "--variable-dir=" + str(variable_dir),
        "same_device": True,
        "tested_launch": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("depot", "runtime-source", "variable-dir"):
        parser.add_argument("--" + arg, required=True, type=Path)
    ns = parser.parse_args()
    try:
        print(json.dumps(cache_preflight(ns.depot, ns.runtime_source, ns.variable_dir)))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"FXFG Runtime cache refused: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
