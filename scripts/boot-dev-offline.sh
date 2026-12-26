#!/bin/bash
# Boot the bound DEV-NATIVE image with the signed FX layer. Networking is disabled by default.
set -euo pipefail
cd "$(dirname "$0")/.."
data=$(cd .local && pwd -P)
dev="$data/environments/DEV-NATIVE"
app="$data/FX/FX Steam Launcher - FXFG 1.10.1.app"
graphics=()
profile=fxfg-1.10.1
domain=io.github.lsjop.protonfx.fxfg
receipt="$data/evidence/cow-receipt.json"
if [[ ${PROTON_FX_BETA10:-} == perf1121 || ${PROTON_FX_BETA10:-} == quality1121 || ${PROTON_FX_BETA10:-} == compare1121 || ${PROTON_FX_BETA10:-} == repair1121 || ${PROTON_FX_BETA10:-} == rebase1121 || ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then
    [[ -z ${PROTON_FX_BETA9:-} && ${PROTON_FX_DEV_FXFG:-0} == 0 ]] || exit 2
    suite="$data/evidence/beta10-1121"
    dev="$suite/DEV-NATIVE"
    receipt="$suite/cow-receipt.json"
    app="$data/FX/FX Steam Launcher - Beta10 1.12.1.app"
    profile=beta10-1.12.1
    domain=io.github.lsjop.protonfx.beta101121
    graphics=(--no-gptk)
elif [[ -n ${PROTON_FX_BETA10:-} ]]; then
    [[ $PROTON_FX_BETA10 == 1 && ${PROTON_FX_BETA9:-} == fxfg1111 ]] || exit 2
fi
case ${PROTON_FX_BETA9:-} in
    '') ;;
    fxfg1111)
        [[ ${PROTON_FX_DEV_FXFG:-0} == 0 ]] || exit 2
        app="$data/FX/FX Steam Launcher - Beta9 1.11.1.app"
        profile=beta9-1.11.1
        domain=io.github.lsjop.protonfx.beta91111
        graphics=(--no-gptk)
        ;;
    dxmt|gptk|fxfg)
        [[ ${PROTON_FX_DEV_FXFG:-0} == 0 ]] || exit 2
        app="$data/FX/FX Steam Launcher - Beta9 1.11.0.app"
        profile=beta9-1.11.0
        domain=io.github.lsjop.protonfx.beta9
        graphics=(--no-gptk)
        if [[ $PROTON_FX_BETA9 == gptk ]]; then
            framework=${PROTON_FX_D3DMETAL:?Provide the local Apple framework}
            [[ $framework == /*/D3DMetal.framework && -d $framework ]]
            codesign --verify --strict -R='anchor apple and identifier "com.apple.D3DMetal"' "$framework"
            graphics=(--gptk "$framework")
        fi
        ;;
    *) exit 2 ;;
esac
disk="$dev/steamos.img"
fixture=0
case "${1:-}" in
    --fxfg-fixture-30|--fxfg-fixture-60)
        [[ $# -eq 1 && ${PROTON_FX_DEV_FXFG:-0} == 1 ]] || {
            echo "Fixture requires the existing bound DEV executor and no online arguments." >&2
            exit 2
        }
        fixture=${1##*-}
        shift
        ;;
esac
if [[ $# -gt 2 || ($# -eq 2 && ($1 != --verify-running || $2 != --online)) ||
      ($# -eq 1 && $1 != --preflight && $1 != --verify-running && $1 != --online) ]]; then
    echo "Usage: bash scripts/boot-dev-offline.sh [--preflight|--online|--fxfg-fixture-30|--fxfg-fixture-60|--verify-running [--online]]" >&2
    exit 2
fi
python3 - "$disk" "$app" "$receipt" <<'PY'
import json
from pathlib import Path
import stat
import sys

disk, app, receipt_path = map(Path, sys.argv[1:])
receipt = json.loads(receipt_path.read_text())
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
if [[ ${PROTON_FX_BETA10:-} == perf1121 || ${PROTON_FX_BETA10:-} == quality1121 || ${PROTON_FX_BETA10:-} == compare1121 || ${PROTON_FX_BETA10:-} == repair1121 || ${PROTON_FX_BETA10:-} == rebase1121 || ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then
    codesign --verify --deep --strict "$app"
    for key in CFBundleShortVersionString CFBundleVersion; do
        test "$(plutil -extract "$key" raw "$app/Contents/Info.plist")" = 1.12.1
    done
    test "$(plutil -extract SteamacGitCommit raw "$app/Contents/Info.plist")" = b131bc3aa9
    test "$(shasum -a 256 < "$wmtr" | awk '{print $1}')" = ed1ccbd00ba4b16e0ad6cb4b73e635aa61e2cd6cbf459136f514d9e3b00adb19
    test "$(shasum -a 256 < "$layer" | awk '{print $1}')" = dabc4897b6f4304e51e521f19737cf1eaaa6879cff6bd33c1ba434837aa6b7b4
    if [[ $PROTON_FX_BETA10 == tail1121 ]]; then
        candidate="$suite/tail"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = fbfdf8299f6b00b6663f88f5b4ea03c0ca0909ed8673eb1b430bb0d1e8983909
    elif [[ $PROTON_FX_BETA10 == split1121 ]]; then
        candidate="$suite/split"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = b2d8aba9c95347344138c01f91e7ba93013ecae24ffd6a4bd977a8769458897b
    elif [[ $PROTON_FX_BETA10 == rebase1121 ]]; then
        candidate="$suite/rebase"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = dd85016aa5e143c94377723814f8c961682962a5df4b82930b7b7ffcfc64c980
    elif [[ $PROTON_FX_BETA10 == repair1121 ]]; then
        candidate="$suite/repair"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = e164d6687f00bd9e0e905fbaec743c5e8d72473917a2e96149e4e9d6328bc0c8
    elif [[ $PROTON_FX_BETA10 == compare1121 ]]; then
        candidate="$suite/compare"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = 17b606a3f63f461edf564ebc817c587ad7ac98a077d9d88ec480b51534580c92
    elif [[ $PROTON_FX_BETA10 == quality1121 ]]; then
        candidate="$suite/quality"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = 96af99de41fa613098b296c4e83590f7f798a70b4988a30597a55f0f1e56a389
    else
        candidate="$suite/perf"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = 2e19c55a47213547d38b50f2cf84b482ed6567ecdc65cf2df3bf798203657cc1
    fi
    (cd "$candidate" && ./verify)
    fxfg="$candidate/payload"
    vendor="$wmtr"
    wmtr="$fxfg/libwmtr_host.dylib"
    codesign --verify --strict "$wmtr"
    export PROTON_FX_FXFG_TRACE_ON_ONLY=1
elif [[ ${PROTON_FX_BETA9:-} == fxfg1111 ]]; then
    codesign --verify --deep --strict "$app"
    for key in CFBundleShortVersionString CFBundleVersion; do
        test "$(plutil -extract "$key" raw "$app/Contents/Info.plist")" = 1.11.1
    done
    test "$(plutil -extract SteamacGitCommit raw "$app/Contents/Info.plist")" = fb18a5c101
    test "$(shasum -a 256 < "$wmtr" | awk '{print $1}')" = 979ce4b7806476b06ff1b10afa0703881f92ea4484a2d19274654933d285cef3
    test "$(shasum -a 256 < "$layer" | awk '{print $1}')" = 19077cde7318b6757a8939c01721a004b83b763554d80cb38a159a3ff5a69800
    test "$(shasum -a 256 < "$data/evidence/verify" | awk '{print $1}')" = ec66a5529d8da56a85dc1d49d5c36647fb3c38a036ba481324f9dfaa3872e516
    (cd "$data/evidence" && ./verify)
elif [[ -n ${PROTON_FX_BETA9:-} ]]; then
    test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")" = 1.11.0
    test "$(shasum -a 256 < "$wmtr" | awk '{print $1}')" = cb5482c80d2af55a937c68ab9223c100102eef3997c21265bf7afe499bf4e3ee
fi
if [[ ${PROTON_FX_BETA9:-} == fxfg || ${PROTON_FX_BETA9:-} == fxfg1111 ]]; then
    python3 scripts/stage_beta9_fxfg.py
    [[ $PROTON_FX_BETA9 == fxfg1111 ]] || test "$(shasum -a 256 < "$layer" | awk '{print $1}')" = 53538d49ce4e7e007a27c99be439a4fcefc4168175b41da5606840fd75653153
    fxfg="$data/artifacts/fxfg-beta9"
    if [[ ${PROTON_FX_BETA10:-} == 1 ]]; then
        candidate="$data/evidence/beta10"
        test "$(shasum -a 256 < "$candidate/verify" | awk '{print $1}')" = 5304c6c06f614637568298decd98934fd730b3248b49c3e5ba78a4d332551aa6
        (cd "$candidate" && ./verify)
        fxfg="$candidate/payload"
        export PROTON_FX_FXFG_TRACE_ON_ONLY=1
        profile=beta10-1.11.1
        domain=io.github.lsjop.protonfx.beta101111
    fi
    vendor="$wmtr"
    wmtr="$fxfg/libwmtr_host.dylib"
    codesign --verify --strict "$wmtr"
fi
for component in "$executable" "$layer" "$wmtr"; do
    [[ -f "$component" && ! -L "$component" && $(stat -f '%l' "$component") == 1 ]] || {
        echo "Unexpected FX component identity: $component" >&2
        exit 1
    }
done

if [[ ${1:-} == --verify-running ]]; then
    python3 - "$executable" "$disk" "$layer" "${2:-}" "$wmtr" "${graphics[@]+"${graphics[@]}"}" <<'PY'
import subprocess
import sys

executable, disk, layer, network_mode, app_wmtr, *graphics = sys.argv[1:]
from pathlib import Path
baseline = str(Path(disk.replace("/DEV-NATIVE/", "/BASELINE/")).resolve(strict=True))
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
        if graphics:
            expected = " --wmtr-lib " + app_wmtr + " " + " ".join(graphics) + " --frame-dump "
            if expected not in command:
                sys.exit("Unexpected Beta.9 graphics binding")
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

if [[ ${1:-} == --preflight ]]; then
    echo "DEV image binding and FX signature verified."
    exit 0
fi
# Stop for an active FX worker or a held DEV image, not desktop activity.
if pids=$(/usr/bin/pgrep -x steamac-vm 2>&1); then
    echo "Cannot start a second DEV VM: existing FX worker PID(s): $pids" >&2
    exit 1
elif [[ $? != 1 || -n $pids ]]; then
    echo "Could not verify whether an FX worker is running." >&2
    exit 1
fi
if disk_holders=$(/usr/sbin/lsof -n -t "$disk" 2>&1); then
    echo "Cannot boot the bound DEV image: it is held by PID(s): $disk_holders" >&2
    exit 1
elif [[ $? != 1 || -n $disk_holders ]]; then
    echo "Could not verify whether the bound DEV image is in use." >&2
    exit 1
fi
umask 077
unset PROTON_FX_FXFG_CONTROL PROTON_FX_FXFG_VENDOR PROTON_FX_FXFG_FIXTURE_RATE
if [[ ${PROTON_FX_DEV_FXFG:-0} == 1 ]]; then
    fxfg="$data/artifacts/fxfg-1.10.1"
    test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")" = 1.10.1
    codesign --verify --strict "$wmtr"
    test "$(shasum -a 256 < "$wmtr" | awk '{print $1}')" = "$(cat "$fxfg/vendor.sha256")"
    (cd "$fxfg" && shasum -a 256 -c SHA256SUMS)
    codesign --verify --strict "$fxfg/libwmtr_host.dylib"
    export PROTON_FX_FXFG_VENDOR="$wmtr"
    export PROTON_FX_FXFG_CONTROL="$data/config/fxfg"
    mkdir -p -m 700 "$PROTON_FX_FXFG_CONTROL"
    test "$PROTON_FX_FXFG_CONTROL" = "$(cd "$PROTON_FX_FXFG_CONTROL" && pwd -P)"
    wmtr="$fxfg/libwmtr_host.dylib"
    if ((fixture)); then
        export PROTON_FX_FXFG_OFFSCREEN_REAL=1
        export PROTON_FX_FXFG_FIXTURE_RATE="$fixture"
        echo "FXFG controlled fixture only: do not run a game in this session." >&2
    fi
fi
if [[ ${PROTON_FX_BETA9:-} == fxfg || ${PROTON_FX_BETA9:-} == fxfg1111 || ${PROTON_FX_BETA10:-} == perf1121 || ${PROTON_FX_BETA10:-} == quality1121 || ${PROTON_FX_BETA10:-} == compare1121 || ${PROTON_FX_BETA10:-} == repair1121 || ${PROTON_FX_BETA10:-} == rebase1121 || ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then
    [[ ${PROTON_FX_FXFG_SESSION_KEY:-} =~ ^[0-9a-f]{64}$ ]] || exit 2
    # A fresh directory per worker prevents stale intent and claim reuse.
    PROTON_FX_FXFG_CONTROL=$(mktemp -d "$data/config/fxfg-beta9.XXXXXXXX")
    export PROTON_FX_FXFG_CONTROL
    printf 'DEV FXFG control: %s\n' "$PROTON_FX_FXFG_CONTROL" >&2
    printf '0\n' > "$PROTON_FX_FXFG_CONTROL/enabled"
    export PROTON_FX_FXFG_VENDOR="$vendor" PROTON_FX_FXFG_BOUND_SESSION=1
    export PROTON_FX_FXFG_IMAGE=1 PROTON_FX_FXFG_OFFSCREEN_REAL=1
    export PROTON_FX_FXFG_INPUT_LIBRARY="$fxfg/FXFGInputs.metallib" WMTR_DRAWABLES=3
fi
fx_home="$data/config/fx-home-$profile"
logs="$data/logs"
tmp="$data/cache/tmp"
mkdir -p "$fx_home/Library/Preferences" "$logs" "$tmp"
for directory in "$fx_home" "$logs" "$tmp"; do
    [[ $directory == "$(cd "$directory" && pwd -P)" ]] || exit 1
done

export STEAMAC_DEFAULTS_DOMAIN="$domain"
export STEAMAC_GAME_STATS_FILE="$fx_home/Library/Application Support/Proton-FX/game-stats.json"
export STEAMAC_STREAM_DIR="$fx_home/Library/Application Support/Proton-FX/stream"
export HOME="$fx_home" CFFIXED_USER_HOME="$fx_home" TMPDIR="$tmp"
unset STEAMAC_VM_CHILD STEAMAC_RUN_DIR STEAMAC_NET_SOCK STEAMAC_BOOT STEAMAC_PROFILE_DRIVER
/usr/bin/defaults write "$STEAMAC_DEFAULTS_DOMAIN" shareGameStats -bool false
mkdir -p "$(dirname "$STEAMAC_GAME_STATS_FILE")"
network=(--no-net)
cpus=4
if [[ ${1:-} == --online ]]; then
    network=(--gvproxy "$app/Contents/Resources/gvproxy" --perf-stats)
    cpus=8
fi
exec "$executable" \
    --disk "$disk" --disk "$layer:ro" \
    --no-share --no-share-library "${network[@]}" --no-ssh --no-lan-remote-play \
    --no-crash-reports --cpus "$cpus" --mem "${PROTON_FX_DEV_MEM_MIB:-6144}" --display 1920x1080 --refresh 120 \
    --cmdline 'console=hvc0 loglevel=4 rootwait protonfx.dev_native=1' \
    --wmtr-lib "$wmtr" ${graphics[@]+"${graphics[@]}"} \
    --frame-dump "$logs/$profile-frame.png" \
    --log "$logs/$profile-console.log"
