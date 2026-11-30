#!/bin/bash
# Boot the bound DEV-NATIVE image with the signed FX layer and no network.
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

if [[ ${1:-} == --preflight ]]; then
    echo "DEV image binding and FX signature verified."
    exit 0
fi
if pgrep -x steamac-vm >/dev/null; then
    echo "FX is active. Defer this VM boot until the host session is idle." >&2
    exit 1
fi
umask 077
export STEAMAC_DEFAULTS_DOMAIN=io.github.lsjop.protonfx.native
export STEAMAC_GAME_STATS_FILE="$root/.local/evidence/dev-native-game-stats.json"
export STEAMAC_STREAM_DIR="$dev/stream"
/usr/bin/defaults write "$STEAMAC_DEFAULTS_DOMAIN" shareGameStats -bool false
exec "$app/Contents/MacOS/steamac-vm" \
    --disk "$disk" --disk "$app/Contents/Resources/steamac-layer.img:ro" \
    --no-share --no-share-library --no-net --no-ssh \
    --no-crash-reports --cpus 4 --mem "${PROTON_FX_DEV_MEM_MIB:-6144}" --display 1920x1080 --refresh 120 \
    --wmtr-lib "$app/Contents/Frameworks/libwmtr_host.dylib" \
    --frame-dump "$root/.local/evidence/dev-native-frame.png" \
    --log "$root/.local/evidence/dev-native-offline-console.log"
