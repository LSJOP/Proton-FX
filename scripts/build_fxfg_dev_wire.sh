#!/usr/bin/env bash
# Cross-build an internal DEV companion. This does not install or activate it.
set -euo pipefail
umask 077
if [[ $# != 1 ]]; then
  echo "usage: ZIG=/abs/zig LLVM_MINGW_BIN=/abs/bin $0 /abs/new-output" >&2
  exit 2
fi
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
out=$1
: "${ZIG:?set the path to the pinned Zig 0.13.0 binary}"
: "${LLVM_MINGW_BIN:?set the path to the pinned LLVM MinGW bin directory}"
[[ "$out" = /* && "$out" != */ && ! -e "$out" && ! -L "$out" ]]
[[ "$ZIG" = /* && "$LLVM_MINGW_BIN" = /* && -x "$ZIG" ]]
[[ "$("$ZIG" version)" = 0.13.0 ]]
pecc="$LLVM_MINGW_BIN/x86_64-w64-mingw32-clang"
readobj="$LLVM_MINGW_BIN/llvm-readobj"
readelf="$LLVM_MINGW_BIN/llvm-readelf"
for tool in "$pecc" "$readobj" "$readelf"; do [[ -x "$tool" ]]; done
[[ "$("$pecc" --version)" = *"23.1.7"* && "$("$pecc" --version)" = *"6532c21545b74e8dbc62183785d397da73e2442e"* ]]
parent=$(cd -- "$(dirname -- "$out")" && pwd -P)
[[ "$parent/$(basename -- "$out")" = "$out" ]]
stage=$(mktemp -d "$parent/.fxfg-dev-wire.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cd -- "$root"
export LC_ALL=C SOURCE_DATE_EPOCH=0
"$ZIG" cc -target x86_64-linux-gnu -std=c11 -O2 -fPIC -shared \
  -fvisibility=hidden -fdebug-prefix-map="$root"=. -Werror -Wall -Wextra \
  -o "$stage/fxfg_devlayer_v1.so" fxfg/FXFGDevWinePairUnixSeqpacket.c
"$pecc" -shared -std=c11 -O2 -Werror -Wall -Wextra -fdebug-prefix-map="$root"=. \
  -Wl,--no-insert-timestamp '-DFXFG_DEV_DXMT_COMPONENT_ROOT=L"C:\\fxfg-dev-pair-qa"' \
  -o "$stage/fxfg_devlayer_v1.dll" fxfg/FXFGDevWinePairPE.c
"$readelf" -h -d -W --dyn-syms "$stage/fxfg_devlayer_v1.so" > "$stage/unix-abi.txt"
"$readobj" --file-headers --coff-exports "$stage/fxfg_devlayer_v1.dll" > "$stage/pe-abi.txt"
grep -q 'Advanced Micro Devices X86-64' "$stage/unix-abi.txt"
grep -Eq 'OBJECT[[:space:]]+GLOBAL[[:space:]]+DEFAULT[[:space:]]+[0-9]+[[:space:]]+__wine_unix_call_funcs$' "$stage/unix-abi.txt"
grep -q 'IMAGE_FILE_MACHINE_AMD64' "$stage/pe-abi.txt"
grep -q 'Name: fxfg_dev_dxmt_event_v1$' "$stage/pe-abi.txt"
(
  cd "$stage"
  shasum -a 256 fxfg_devlayer_v1.so fxfg_devlayer_v1.dll > SHA256SUMS
)
{
  printf 'Scope: internal DEV fixture; not a production or signed component.\n'
  printf 'Zig: '; "$ZIG" version
  "$pecc" --version
  shasum -a 256 fxfg/FXFGDevWinePairUnixSeqpacket.c fxfg/FXFGDevWinePairPE.c \
    fxfg/FXFGDevWinePair.h fxfg/FXFGDevDXMTCompanion.h fxfg/FXFGDevGuestWire.h fxfg/FXFGDevDXMTProbe.h
} > "$stage/source-correspondence.txt"
# No replacement: a competing builder must choose its own output name.
mkdir -- "$out"
for name in fxfg_devlayer_v1.so fxfg_devlayer_v1.dll SHA256SUMS unix-abi.txt pe-abi.txt source-correspondence.txt; do
  mv -- "$stage/$name" "$out/$name"
done
