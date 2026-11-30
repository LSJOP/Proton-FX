#!/bin/bash
# First boot for host binding and an offline recovery check.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
dev="$root/.local/environments/DEV-NATIVE"
app="$dev/FX Steam Launcher.app"
disk="$dev/steamos.img"
[[ $# == 0 ]] || { echo "Usage: bash scripts/boot-dev-offline.sh" >&2; exit 2; }
[[ $(sysctl -n kern.memorystatus_vm_pressure_level) == 1 ]] || {
    echo "Host memory pressure is above normal. DEV boot deferred." >&2
    exit 1
}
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
umask 077
export STEAMAC_DEFAULTS_DOMAIN=io.github.lsjop.protonfx.native
exec "$app/Contents/MacOS/steamac-vm" \
    --disk "$disk" --no-share --no-share-library --no-net --no-ssh \
    --no-crash-reports --cpus 8 --mem 12288 --display 1920x1080 --refresh 120 \
    --wmtr-lib "$app/Contents/Frameworks/libwmtr_host.dylib" \
    --log "$root/.local/evidence/dev-native-offline-console.log"
