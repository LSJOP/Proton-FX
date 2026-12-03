#!/usr/bin/env bash
set -euo pipefail

lab="$PWD/.local/build/fex-syscall-trap-flag"
control="$PWD/.local/artifacts/fex-syscall-trap-flag"
work="$lab/shufps"
mkdir -p "$work"
runtime=$(mktemp -d)
trap 'rm -rf "$runtime"' EXIT
x86_64-linux-gnu-gcc -static -no-pie -O2 -Wall -Wextra -Werror \
    tests/fex_shufps.c tests/fex_shufps.S -o "$work/probe"
entry=$(x86_64-linux-gnu-nm "$work/probe" | awk '$3 == "shufps_count_block" {sub(/^0+/, "", $1); print $1}')
test -n "$entry"

count_block() {
    local exe=$1 variant=$2
    local state="$work/$variant"
    mkdir -p "$state"
    local home="$runtime/$variant"
    mkdir -p "$home"
    if ! HOME="$home" XDG_RUNTIME_DIR="$home" FEX_APP_DATA_LOCATION="$home" \
        FEX_DISKCACHE=0 FEX_NEEDSSECCOMP=1 FEX_SILENTLOG=0 FEX_DISASSEMBLE=stats FEX_OUTPUTLOG=stderr \
        timeout 30 "$exe" "$work/probe" > "$state/result.txt" 2> "$state/jit.txt"; then
        cat "$state/result.txt" >&2
        tail -30 "$state/jit.txt" >&2
        return 1
    fi
    cat "$state/result.txt" >&2
    if ! awk -v entry="RIP: 0x$entry" '
        index($0, entry) && $NF == substr(entry, 6) {matched=1; next}
        /RIP: 0x/ {matched=0}
        matched && /Host Code instructions:/ {print $NF; matches++}
        END {if (matches != 1) exit 1}
    ' "$state/jit.txt"; then
        printf 'No unique JIT count for entry %s (%s)\n' "$entry" "$variant" >&2
        head -10 "$state/jit.txt" >&2
        return 1
    fi
}

stock=$(count_block "$control/FEX" control)
git -C "$lab/source" apply "$PWD/patches/fex-shufps-single-source.patch"
cmake --build "$lab/build" --target FEX FEXServer -j"$(nproc)" \
    > "$work/build.log" 2>&1 || { tail -90 "$work/build.log"; exit 1; }
candidate=$(count_block "$lab/build/Bin/FEX" candidate)
printf 'ARM64 instructions in the same SHUFPS broadcast block: %s -> %s\n' "$stock" "$candidate"
[[ "$stock" =~ ^[0-9]+$ && "$candidate" =~ ^[0-9]+$ && "$candidate" -lt "$stock" ]]
