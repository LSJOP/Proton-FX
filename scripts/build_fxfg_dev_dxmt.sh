#!/usr/bin/env bash
# Build and inspect the isolated DXMT witness against signed FX 1.10.1.
# Offline, no VM, no app/image changes, no release.
set -euo pipefail
umask 077
if [[ $# != 4 ]]; then
  echo "usage: $0 /abs/new-output /abs/FX-source /abs/pinned-cache /abs/signed-FX.app" >&2
  exit 2
fi
repo=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
out=$1 source=$2 cache=$3 app=$4
mode=${FXFG_DXMT_WITNESS_MODE:-dev}
[[ "$mode" == dev || "$mode" == session ]]
[[ "$out" = /* && ! -e "$out" && ! -L "$out" && "$out" != */ ]]
parent=$(cd -- "$(dirname -- "$out")" && pwd -P)
[[ "$parent/$(basename -- "$out")" = "$out" ]]
for dir in "$source" "$cache" "$app"; do [[ "$dir" = /* && -d "$dir" ]]; done
fx=62e3371f3ae2aaa0af12dec304e5cc14e105c345
dxmt=e94c312f5c054263acf261cfa109edf13e757587
llvm=llvm-mingw-20260908-ucrt-macos-universal
export LC_ALL=C SOURCE_DATE_EPOCH=1767225600
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_DATE=2026-01-01T00:00:00Z GIT_COMMITTER_DATE=2026-01-01T00:00:00Z

# Verify the offline archives against the exact signed FX source release's pins.
check_hash() {
  local expected=$1 file=$2 digest
  [[ -f "$file" ]]
  digest=$(shasum -a 256 < "$file")
  [[ "${digest%% *}" = "$expected" ]]
}
check_hash fcdc10e14f1a7b42c8136c819807cbc42157f2d78eccdb34c82131cb3a929bf3 "$cache/dxmt/dxmt-$dxmt.tar.gz"
check_hash 9c1b8bbfd2d6c758fac4d93c2808a46bc1eee429fe656b4f21b29e02615aa8aa "$cache/dxmt/mingw-directx-headers-9df86f2341616ef1888ae59919feaa6d4fad693d.tar.gz"
check_hash d1dc5d1ecf3a3ced5ed5544c72f1acd0c8e84eb3024d520ecc6b143eec62a149 "$cache/dxmt/$llvm.tar.xz"
check_hash 289c7f19e270a3d3d0a6fdb07691b176c70a0795f6811e5255cba82425de4f10 "$cache/dxmt/wine-8.16-3shain.tar.gz"
[[ "$(git -C "$source" rev-parse "$fx^{commit}")" = "$fx" ]]
git -C "$source" diff --quiet "$fx" -- host/dxmt
codesign --verify --strict -R='anchor apple generic and identifier "es.fxgam.steamac" and certificate leaf[subject.OU] = "V25VKGTW55"' "$app"
[[ "$(defaults read "$app/Contents/Info.plist" CFBundleShortVersionString)" = 1.10.1 ]]
layer="$app/Contents/Resources/steamac-layer.img"
check_hash 9dfacb62667bbd10f357b76a5f56fcd083f40e4bdd85e209b9238df823a6de77 "$layer"
command -v dump.erofs >/dev/null
xcrun -sdk macosx -f metal >/dev/null
arch -x86_64 /usr/bin/true

mkdir -- "$out"
cd -- "$out"
git -C "$source" archive "$fx" host/dxmt | tar -xf -
mkdir -p work/cache/dxmt work/toolchain work/wine evidence
for input in "dxmt-$dxmt.tar.gz" mingw-directx-headers-9df86f2341616ef1888ae59919feaa6d4fad693d.tar.gz; do
  ln -s "$cache/dxmt/$input" "work/cache/dxmt/$input"
done
# Use fresh extraction of checksum-verified build tools, not unbound cached objects.
tar -xf "$cache/dxmt/$llvm.tar.xz" -C work/toolchain
tar -xf "$cache/dxmt/wine-8.16-3shain.tar.gz" -C work/wine
tools="$out/work/toolchain/$llvm/bin"
export PATH="$tools:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
bash host/dxmt/build.sh fetch > evidence/fetch.log 2>&1
src=work/src/dxmt
grep -qx "DXMT_COMMIT=$dxmt" host/dxmt/pin.env
git -C "$src" apply --check "$repo/patches/fxfg-dev-dxmt-provenance.patch"
git -C "$src" apply "$repo/patches/fxfg-dev-dxmt-provenance.patch"
python3 - "$repo" "$src/src/d3d11/meson.build" "$mode" <<'PY'
from pathlib import Path
import sys

root, path, mode = sys.argv[1:]
if any(c in root for c in ("'", "\\", "\n", "\r")):
    raise SystemExit("unsupported source path")
cfg = Path(path)
text = cfg.read_text()
prefix = "  name_prefix         : '',"
link = "d3d11_ld_args      = ['-L' + windows_native_install_dir]"
assert text.count(prefix) == text.count(link) == 1
base = "  cpp_args            : ['-I" + root + "/fxfg', '-DFXFG_DEV_DXMT_PROVENANCE=1', "
if mode == "session":
    flags = base + "'-DFXFG_GUEST_WINDOW_SESSION=1'],"
else:
    flags = (
        "  cpp_args            : ['-I" + root + "/fxfg', '-DFXFG_DEV_DXMT_PROVENANCE=1', "
        "'-DFXFG_DEV_DXMT_COMPONENT_ROOT=L\"C:\\\\fxfg-dev-pair-qa\"'],"
    )
text = text.replace(prefix, prefix + "\n" + flags)
text = text.replace(link, link[:-1] + ", '-Wl,--no-insert-timestamp']")
cfg.write_text(text)
PY
git -C "$src" diff --check
git -C "$src" diff > evidence/dxmt-scoped.diff
meson setup work/build/dxmt-pe "$src" --cross-file "$src/build-win64.txt" \
  --buildtype release --strip --prefix "$out/work/install" \
  -Dwine_install_path="$out/work/wine" -Dbuild_unixlib=false > evidence/setup.log 2>&1
ninja -C work/build/dxmt-pe -j 3 src/d3d11/d3d11.dll src/d3d11/d3d11.dll.postproc > evidence/build.log 2>&1

# Exact signed-vendor layer reference only. Never stage the vendor pair as a distributable payload.
mkdir -m 700 vendor-reference local-candidate
for name in x86_64-windows/d3d11.dll x86_64-windows/winemetal.dll x86_64-unix/winemetal.so; do
  dump.erofs --cat --path="/usr/lib/steamac/dxmt/$name" "$layer" > "vendor-reference/${name##*/}"
done
check_hash a16879942130a406d840b4e2e1cc9f61ff4c1d7238878f2e460d217510e4b5b2 vendor-reference/d3d11.dll
check_hash 8ee1d518f69cc7430e23d3ff231b43914a50fbc45d1def8eee84b1fea17dad22 vendor-reference/winemetal.dll
check_hash 4e89e2573e4dcdf2670019073bd2ada0866dc79e62a70a4383187f0b090f275e vendor-reference/winemetal.so
built=work/build/dxmt-pe/src/d3d11/d3d11.dll
for pair in "$built:candidate" vendor-reference/d3d11.dll:vendor-d3d11 vendor-reference/winemetal.dll:vendor-winemetal; do
  "$tools/llvm-readobj" --file-headers --coff-imports --coff-exports "${pair%:*}" > "evidence/${pair##*:}.abi"
done
"$tools/llvm-readelf" -h -W --dyn-syms vendor-reference/winemetal.so > evidence/vendor-winemetal-unix.abi
python3 "$repo/scripts/check_fxfg_dev_dxmt_abi.py" "$built" evidence "$mode" > evidence/verified-abi.json
cp -- "$built" local-candidate/d3d11.dll
(
  cd local-candidate
  shasum -a 256 d3d11.dll > SHA256SUMS
)
{
  printf 'FX source: %s\nDXMT base: %s\nDXMT reconstructed tree: ' "$fx" "$dxmt"
  git -C "$src" rev-parse HEAD^{tree}
  printf 'FXFG witness source (%s):\n' "$mode"
  if [[ "$mode" == session ]]; then shasum -a 256 "$repo/fxfg/FXFGGuestCompanionPath.h"; fi
  shasum -a 256 "$repo/patches/fxfg-dev-dxmt-provenance.patch" "$repo"/fxfg/FXFGDev{DXMTCompanion,DXMTProbe,WinePair}.h
  printf 'Inputs:\n'
  shasum -a 256 "$cache/dxmt/dxmt-$dxmt.tar.gz" "$cache/dxmt/$llvm.tar.xz" \
    "$cache/dxmt/mingw-directx-headers-9df86f2341616ef1888ae59919feaa6d4fad693d.tar.gz" \
    "$cache/dxmt/wine-8.16-3shain.tar.gz" "$layer"
} > evidence/sources.txt
cat local-candidate/SHA256SUMS
