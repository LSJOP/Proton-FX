#!/usr/bin/env bash
set -euo pipefail

lab=${1:?expected absolute probe directory}
files="$lab/proton-je-11.0-20261014-3/files"
module="$files/lib/wine/x86_64-unix/ntdll.so"
export WINEDEBUG=-all WINEDLLOVERRIDES='winemenubuilder.exe=d'
export PATH="$files/bin:$PATH"
export LD_LIBRARY_PATH="$files/lib64:$files/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

for variant in control candidate; do
    export WINEPREFIX="$lab/prefix-$variant"
    install -m755 "$lab/$variant/ntdll.so" "$module"
    timeout 90 wine wineboot.exe -u > "$lab/$variant/wineboot.log" 2>&1
    timeout 60 wineserver -w
    timeout 60 strace -ff -o "$lab/$variant/trace" \
        -e trace=write,writev,sched_yield,getrusage,select,pselect6,nanosleep,clock_nanosleep \
        wine "$lab/delay.exe" > "$lab/$variant/probe.txt"
    timeout 30 wineserver -w
    cat "$lab/$variant/probe.txt"
    trace=$(rg -l 'PROTONFX_RELATIVE_BEGIN' "$lab/$variant"/trace.*)
    calls=$(sed -n '/PROTONFX_RELATIVE_BEGIN/,/PROTONFX_RELATIVE_END/p' "$trace")
    [[ "$calls" = *PROTONFX_RELATIVE_END* ]]
    printf '%s relative wait:\n%s\n' "$variant" "$calls"
    case "$variant" in
        control)
            [[ "$calls" = *'sched_yield('* ]]
            [[ "$calls" =~ (pselect6|select)\(0, ]]
            ;;
        candidate)
            [[ "$calls" != *'sched_yield('* && "$calls" != *'getrusage('* ]]
            [[ "$calls" =~ (clock_nanosleep|nanosleep)\( ]]
            ;;
    esac
done
