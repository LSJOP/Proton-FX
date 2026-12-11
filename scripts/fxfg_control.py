"""Control the optional FXFG WMTR worker from the host."""
import argparse
import json
import os
from pathlib import Path
import stat
import tempfile
import time

ROOT = Path(os.environ.get("PROTON_FX_FXFG_CONTROL", str((Path(__file__).resolve().parents[1] / ".local").resolve() / "config/fxfg")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("on", "off", "status"))
    action = parser.parse_args().action
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = ROOT.stat()
    if ROOT.resolve() != ROOT or directory.st_uid != os.getuid() or stat.S_IMODE(directory.st_mode) & 0o077:
        raise SystemExit("FXFG needs a private control directory owned by the current user")

    if action != "status":
        with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as temporary:
            try:
                temporary.write("1\n" if action == "on" else "0\n")
                temporary.close()
                os.replace(temporary.name, ROOT / "enabled")
            finally:
                Path(temporary.name).unlink(missing_ok=True)
        return

    try:
        status = json.loads((ROOT / "status.json").read_text())
        age = time.time() - status["updated_at"]
        if status["schema"] != 1 or not 0 <= age < 3 or status["worker_pid"] <= 0:
            raise ValueError("stale or incompatible status")
        os.kill(status["worker_pid"], 0)
    except (OSError, ValueError, TypeError, KeyError):
        status = {"schema": 1, "active": False, "state": "worker_unavailable"}
    print(json.dumps(status, sort_keys=True))


if __name__ == "__main__":
    main()
