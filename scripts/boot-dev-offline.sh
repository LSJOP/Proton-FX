#!/bin/bash
# Boot the bound DEV-NATIVE image with the signed FX layer. Networking is disabled by default.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
dev="$root/.local/environments/DEV-NATIVE"
app="$root/.local/FX/FX Steam Launcher - Proton.app"
disk="$dev/steamos.img"
if [[ $# -gt 2 || ($# -eq 2 && ($1 != --verify-running || $2 != --online)) ||
      ($# -eq 1 && $1 != --preflight && $1 != --verify-running && $1 != --online) ]]; then
    echo "Usage: bash scripts/boot-dev-offline.sh [--preflight|--online|--verify-running [--online]]" >&2
    exit 2
fi
executable="$app/Contents/MacOS/steamac-vm"
layer="$app/Contents/Resources/steamac-layer.img"
wmtr="$app/Contents/Frameworks/libwmtr_host.dylib"
for component in "$executable" "$layer" "$wmtr"; do
    [[ -f "$component" && ! -L "$component" && $(stat -f '%l' "$component") == 1 ]] || {
        echo "Unexpected FX component identity: $component" >&2
        exit 1
    }
done

/usr/bin/python3 -IB - "$app/Contents/Info.plist" <<'PYVERSION'
import plistlib, re, sys
with open(sys.argv[1], 'rb') as info:
    version = plistlib.load(info).get("CFBundleShortVersionString", "")
if not re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,3}", version) or tuple(map(int, version.split(".")))[:2] < (1, 14):
    sys.exit("Update the private DEV copy to FX 1.14.0 or later before testing")
PYVERSION

if [[ ${1:-} == --verify-running ]]; then
    /usr/bin/python3 -IB scripts/dev_disk_guard.py --verify-binding
    /usr/bin/python3 -IB - "$executable" "$disk" "$layer" "${2:-}" <<'PY'
import subprocess
import sys

executable, disk, layer, network_mode = sys.argv[1:]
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
        argv = command.split()
        for flag in ("--no-ssh", "--no-share", "--no-share-library", "--no-lan-remote-play"):
            if flag not in argv:
                sys.exit("DEV FX worker lacks the isolation arguments")
        online = "--no-net" not in argv
        if online != (network_mode == "--online"):
            sys.exit("DEV network mode differs from the requested binding")
        if online:
            # ps prints unquoted paths with spaces. Verify the entire explicit helper argument.
            helper = executable[:-len("MacOS/steamac-vm")] + "Resources/gvproxy"
            if f" --gvproxy {helper} " not in command:
                sys.exit("DEV worker lacks the dedicated network helper or LAN isolation")
if len(owners) != 1:
    sys.exit("Expected a single bound DEV FX worker")
print(f"Verified {'networked' if online else 'offline'} DEV FX worker PID {owners[0]}. Check the authenticated Guest before writing.")
PY
    exit 0
fi

guard=--preflight
umask 077
fx_home="$root/.local/config/fx-home"
logs="$root/.local/logs"
tmp="$root/.local/cache/tmp"
if [[ ${1:-} != --preflight ]]; then
    if pgrep -x steamac-vm >/dev/null || pgrep -x gvproxy >/dev/null || pgrep -x gvproxy-eim >/dev/null; then
        echo "FX is active. Defer this VM boot until the host session is idle." >&2
        exit 1
    fi
    guard=--exec
fi

network=(--no-net)
cpus=4
if [[ ${1:-} == --online ]]; then
    network=(--gvproxy "$app/Contents/Resources/gvproxy" --perf-stats)
    cpus=8
fi
exec /usr/bin/python3 -IB scripts/dev_disk_guard.py "$guard" "$executable" \
    --disk "$disk" --disk "$layer:ro" \
    --no-share --no-share-library "${network[@]}" --no-ssh --no-lan-remote-play \
    --no-crash-reports --cpus "$cpus" --mem "${PROTON_FX_DEV_MEM_MIB:-6144}" --display 1920x1080 --refresh 120 \
    --cmdline 'console=hvc0 loglevel=4 rootwait protonfx.dev_native=1' \
    --wmtr-lib "$wmtr" \
    --frame-dump "$logs/dev-native-frame.png" \
    --log "$logs/dev-native-offline-console.log"
