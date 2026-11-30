#!/bin/bash
# First boot for host binding and an offline recovery check.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
dev="$root/.local/environments/DEV-NATIVE"
app="$dev/FX Steam Launcher.app"
disk="$dev/steamos.img"
if [[ $# -gt 1 || ($# -eq 1 && $1 != --preflight) ]]; then
    echo "Usage: bash scripts/boot-dev-offline.sh [--preflight]" >&2
    exit 2
fi
if pgrep -x steamac-vm >/dev/null; then
    echo "FX is already running. DEV boot deferred." >&2
    exit 1
fi
python3 - "$disk" "$app" <<'PY'
import json
from pathlib import Path
import stat
import sys

disk, app = map(Path, sys.argv[1:])
receipt = json.loads(Path(".local/evidence/cow-receipt.json").read_text())
matches = [item for item in receipt["images"] if item["path"] == str(disk)]
info = disk.lstat()
if (
    len(matches) != 1
    or disk.resolve() != disk
    or app.resolve() != app
    or not stat.S_ISREG(info.st_mode)
    or info.st_nlink != 1
    or (info.st_dev, info.st_ino) != (matches[0]["device"], matches[0]["inode"])
):
    sys.exit("DEV image binding is absent or has changed")
PY
codesign --verify --strict \
    -R='anchor apple generic and certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"' "$app"

python3 - <<'PY'
import re
import subprocess
import sys
import time


def sysctl(key):
    return subprocess.check_output(["/usr/sbin/sysctl", "-n", key], text=True).strip()


samples = []
for index in range(3):
    pressure = sysctl("kern.memorystatus_vm_pressure_level")
    if pressure != "1":
        sys.exit(f"Host memory pressure is not normal (level {pressure}). DEV boot deferred.")
    used = re.search(r"\bused\s*=\s*([0-9.]+)([KMG])\b", sysctl("vm.swapusage"))
    if used is None:
        sys.exit("Could not read current swap usage. DEV boot deferred.")
    value, unit = used.groups()
    samples.append(float(value) * {"K": 1 / 1024, "M": 1, "G": 1024}[unit])
    if index < 2:
        time.sleep(2)

growth = samples[-1] - samples[0]
if samples[0] < samples[1] < samples[2] and growth >= 64:
    sys.exit(f"Swap is actively growing (+{growth:.0f} MiB in about 4 seconds). DEV boot deferred.")
print(f"Host memory pressure normal in all three samples. Swap change {growth:+.1f} MiB.")
PY
if pgrep -x steamac-vm >/dev/null; then
    echo "FX started during preflight. DEV boot deferred." >&2
    exit 1
fi
if [[ ${1:-} == --preflight ]]; then
    echo "DEV offline preflight passed."
    exit 0
fi
umask 077
export STEAMAC_DEFAULTS_DOMAIN=io.github.lsjop.protonfx.native
exec "$app/Contents/MacOS/steamac-vm" \
    --disk "$disk" --disk "$app/Contents/Resources/steamac-layer.img:ro" \
    --no-share --no-share-library --no-net --no-ssh \
    --no-crash-reports --cpus 4 --mem 6144 --display 1920x1080 --refresh 120 \
    --wmtr-lib "$app/Contents/Frameworks/libwmtr_host.dylib" \
    --log "$root/.local/evidence/dev-native-offline-console.log"
