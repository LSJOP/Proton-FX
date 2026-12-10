#!/bin/bash
# Reuse the WineMetal/DXMT implementation in the signed FX 1.9.17 App.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P)
pin=30db882e366ec0eb0b8ca16524ff43fb26c7eb03
source="$root/.local/build/fxfg-source-$pin"
out="$root/.local/artifacts/fxfg"
app="$root/.local/FX/FX Steam Launcher - Proton.app"
stock="$app/Contents/Frameworks/libwmtr_host.dylib"

mkdir -p "$source" "$out"
if [[ ! -d "$source/.git" ]]; then
    git -C "$source" init -q
    git -C "$source" fetch --quiet --no-tags --depth=1 https://github.com/fxgl/steamac.git "$pin"
    git -C "$source" checkout --quiet --detach FETCH_HEAD
fi
test "$(git -C "$source" rev-parse HEAD)" = "$pin"
git -C "$source" diff --exit-code -- .
if [[ ! -d "$source/work/src/dxmt/include/native/directx" ]]; then
    bash "$source/host/dxmt/build.sh" fetch
fi

staging=$(mktemp -d "$out/build.XXXXXXXX")
trap 'rm -rf "$staging"' EXIT
git -C "$source" show HEAD:wmtr/src/wmtr_host.m > "$staging/wmtr_host.m"
# Apply the tracked patch to the build input without touching the shared upstream.
mkdir -p "$staging/wmtr/src"
mv "$staging/wmtr_host.m" "$staging/wmtr/src/"
(cd "$staging" && patch -s -p1 < "$root/patches/wmtr-fxfg-host.patch")
flags=(-arch arm64 -mmacosx-version-min=15.0 -O2 -Wall -Wno-unused-function)
includes=(-I "$root/fxfg" -I "$source/wmtr/include" -I "$source/wmtr/src"
    -I "$source/host/vrhost/include" -I "$source/guest/vr/include"
    -I "$source/work/src/dxmt/src/winemetal" -I "$source/work/src/dxmt/src/airconv")
for input in "$staging/wmtr/src/wmtr_host.m" "$source/wmtr/src/wmtr_vr.m"; do
    xcrun clang "${flags[@]}" "${includes[@]}" -DFXFG_HOST \
        -DWMTRCallbackState=FXFGWMTRCallbackState -DWMTRStreamLayerObserver=FXFGWMTRStreamLayerObserver -c "$input" -o "$staging/$(basename "$input").o"
done
for input in FXFGControl FXFGInterpolator FXFGVendor; do
    xcrun clang "${flags[@]}" -Wextra -Werror -fobjc-arc -c "$root/fxfg/$input.m" -o "$staging/$input.o"
done
xcrun clang "${flags[@]}" -std=c11 -Wextra -Werror -c "$root/fxfg/FXFGFrameGate.c" -o "$staging/FXFGFrameGate.o"
xcrun clang "${flags[@]}" -dynamiclib -install_name @rpath/libwmtr_fxfg_host.dylib \
    "$staging"/*.o -framework Metal -framework MetalFX -framework Foundation \
    -framework QuartzCore -framework Cocoa -framework IOSurface -o "$staging/libwmtr_host.dylib"
codesign -s - "$staging/libwmtr_host.dylib"
codesign --verify --strict "$staging/libwmtr_host.dylib"

if [[ ${1:-} == --check ]]; then
    xcrun nm -gU "$staging/libwmtr_host.dylib" | grep -w _wmtr_host_abi_version
    if [[ -n ${2:-} ]]; then
        # Compile-only delivery. No vendor digest or local deployment receipt.
        [[ "$2" == /* && ! -e "$2" ]]
        cp "$staging/libwmtr_host.dylib" "$2"
    fi
    exit
fi
test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")" = 1.9.17
codesign --verify --strict \
    -R='anchor apple generic and certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"' "$app"
codesign --verify --strict "$stock"
shasum -a 256 < "$stock" | awk '{print $1}' > "$staging/vendor.sha256"
mv "$staging/vendor.sha256" "$out/"
mv "$staging/libwmtr_host.dylib" "$out/"
(cd "$out" && shasum -a 256 libwmtr_host.dylib > SHA256SUMS)
printf '%s\n' "$out/libwmtr_host.dylib"
