#!/bin/bash
# Boot the bound DEV-NATIVE image with the signed FX layer and no network.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
dev="$root/.local/environments/DEV-NATIVE"
app="$root/.local/FX/FX Steam Launcher - Proton.app"
disk="$dev/steamos.img"
if [[ $# -gt 1 || ($# -eq 1 && $1 != --preflight && $1 != --verify-running) ]]; then
    echo "Usage: bash scripts/boot-dev-offline.sh [--preflight|--verify-running]" >&2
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
    or app.resolve(strict=True) != app
    or not stat.S_ISREG(info.st_mode)
    or info.st_nlink != 1
    or (info.st_dev, info.st_ino) != (matches[0]["device"], matches[0]["inode"])
):
    sys.exit("DEV image binding is absent or has changed")
PY
codesign --verify --strict \
    -R='anchor apple generic and certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"' "$app"
executable="$app/Contents/MacOS/steamac-vm"
layer="$app/Contents/Resources/steamac-layer.img"
wmtr="$app/Contents/Frameworks/libwmtr_host.dylib"
for component in "$executable" "$layer" "$wmtr"; do
    [[ -f "$component" && ! -L "$component" && $(stat -f '%l' "$component") == 1 ]] || {
        echo "Unexpected FX component identity: $component" >&2
        exit 1
    }
done

if [[ ${1:-} == --verify-running ]]; then
    python3 - "$executable" "$disk" "$layer" <<'PY'
import subprocess
import sys

executable, disk, layer = sys.argv[1:]
baseline = disk.replace("/DEV-NATIVE/", "/BASELINE/")
result = subprocess.run(
    ["/usr/sbin/lsof", "-nP", "-Fpfan", executable, disk, layer, baseline],
    capture_output=True, text=True,
)
if result.returncode not in (0, 1) or result.stderr.strip():
    sys.exit("Unable to verify FX open files")
processes = {}
for line in result.stdout.splitlines():
    key, value = line[:1], line[1:]
    if key == "p":
        files = processes.setdefault(value, [])
    elif key == "f":
        fd, access = value, ""
    elif key == "a":
        access = value
    elif key == "n":
        files.append((fd, access, value))

owners = []
for pid, files in processes.items():
    if any(path == baseline for _, _, path in files):
        sys.exit("BASELINE is open")
    if any(path == disk for _, _, path in files):
        owners.append(pid)
        required = any(fd == "txt" and path == executable for fd, _, path in files)
        required &= any(mode in ("u", "w") and path == disk for _, mode, path in files)
        required &= any(mode == "r" and path == layer for _, mode, path in files)
        if not required:
            sys.exit("DEV disk holder does not match the signed FX worker and read-only layer")
        command = subprocess.check_output(["/bin/ps", "-ww", "-p", pid, "-o", "command="], text=True)
        for flag in ("--no-net", "--no-ssh", "--no-share", "--no-share-library"):
            if flag not in command.split():
                sys.exit("DEV FX worker lacks the offline isolation arguments")
if len(owners) != 1:
    sys.exit("Expected a single bound DEV FX worker")
print(f"Verified offline DEV FX worker PID {owners[0]}. Check the authenticated Guest before writing.")
PY
    exit 0
fi

if [[ ${1:-} == --preflight ]]; then
    echo "DEV image binding and FX signature verified."
    exit 0
fi
if pgrep -x steamac-vm >/dev/null || pgrep -x gvproxy >/dev/null; then
    echo "FX is active. Defer this VM boot until the host session is idle." >&2
    exit 1
fi
umask 077
fx_home="$root/.local/config/fx-home"
logs="$root/.local/logs"
tmp="$root/.local/cache/tmp"
mkdir -p "$fx_home/Library/Preferences" "$logs" "$tmp"
for directory in "$fx_home" "$logs" "$tmp"; do
    [[ $directory == "$(cd "$directory" && pwd -P)" ]] || exit 1
done

export STEAMAC_DEFAULTS_DOMAIN=io.github.lsjop.protonfx.native
export STEAMAC_GAME_STATS_FILE="$fx_home/Library/Application Support/Proton-FX/game-stats.json"
export STEAMAC_STREAM_DIR="$fx_home/Library/Application Support/Proton-FX/stream"
export HOME="$fx_home" CFFIXED_USER_HOME="$fx_home" TMPDIR="$tmp"
unset STEAMAC_VM_CHILD STEAMAC_RUN_DIR STEAMAC_NET_SOCK STEAMAC_BOOT STEAMAC_PROFILE_DRIVER
/usr/bin/defaults write "$STEAMAC_DEFAULTS_DOMAIN" shareGameStats -bool false
mkdir -p "$(dirname "$STEAMAC_GAME_STATS_FILE")"
exec "$executable" \
    --disk "$disk" --disk "$layer:ro" \
    --no-share --no-share-library --no-net --no-ssh --no-lan-remote-play \
    --no-crash-reports --cpus 4 --mem "${PROTON_FX_DEV_MEM_MIB:-6144}" --display 1920x1080 --refresh 120 \
    --cmdline 'console=hvc0 loglevel=4 rootwait protonfx.dev_native=1' \
    --wmtr-lib "$wmtr" \
    --frame-dump "$logs/dev-native-frame.png" \
    --log "$logs/dev-native-offline-console.log"
