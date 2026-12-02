#!/bin/bash
set -euo pipefail
lab=${WINE_PROBE_BUILD:?}
out=${WINE_PROBE_OUTPUT:?}
files="$lab/proton-je-11.0-20261014-3/files"
export WINEPREFIX="$lab/prefix"
export WINEDEBUG=-all
export WINEDLLOVERRIDES='winemenubuilder.exe=d'
export PATH="$files/bin:$PATH"
export LD_LIBRARY_PATH="$files/lib64:$files/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
cd "$lab"
truncate -s 65536 view-data.bin
printf P | dd of=view-data.bin conv=notrunc status=none
timeout 90 wine wineboot.exe -u > "$out/wineboot.log" 2>&1
timeout 20 wineserver -w
set_server() {
    install -m755 "$lab/server/$1/wineserver" "$files/bin/wineserver"
}
sample_server() {
    local marker=$1 pid=$2 sample=$3 server
    while kill -0 "$pid" 2>/dev/null; do
        if grep -aq "^$marker" "$sample"; then
            server=$(pgrep -u "$(id -u)" -x wineserver | tail -1)
            if [ -n "$server" ]; then
                awk -v stage="$marker" '{print stage,"server CPU ticks",$14+$15}' "/proc/$server/stat"
                grep -E '^(Rss|Pss|SwapPss):' "/proc/$server/smaps_rollup"
            fi
            return
        fi
        sleep .08
    done
}
for test in views xinput; do
    for label in A1 B1 B2 A2; do
        case "$label" in A*) variant=control ;; B*) variant=patched ;; esac
        if [ "$test" = views ]; then
            if [ "$variant" = control ]; then set_server control; else set_server indexed; fi
        else
            set_server control
            install -m755 "$lab/xinput/$variant/xinput1_4.dll" "$files/lib/wine/x86_64-windows/xinput1_4.dll"
        fi
        sample="$out/$test-$label.csv"
        timeout 65 wine "$lab/$test.exe" > "$sample" 2> "$out/$test-$label.log" &
        pid=$!
        if [ "$test" = views ]; then
            { sample_server PEAK "$pid" "$sample"; sample_server END "$pid" "$sample"; } > "$out/$test-$label-server.txt"
        fi
        wait "$pid"
        timeout 20 wineserver -w
        cat "$sample"
    done
done
install -m755 "$lab/vprot/ntdll.so" "$files/lib/wine/x86_64-unix/ntdll.so"
WINEDEBUG=-all,+vprotmap timeout 65 wine "$lab/views.exe" > "$out/vprot.csv" 2> "$out/vprot.log" &
pid=$!
deadline=$((SECONDS + 55))
while kill -0 "$pid" 2>/dev/null && [ "$SECONDS" -lt "$deadline" ]; do
    if grep -aq '^PEAK' "$out/vprot.csv"; then
        view_pid=$(pgrep -u "$(id -u)" -x views.exe | head -1)
        if [ -n "$view_pid" ]; then
            awk '/^[0-9a-f]+-[0-9a-f]+ / { tagged = /\[anon:wine-vprot\]/; count += tagged }
                tagged && /^Rss:/ { rss += $2 }
                tagged && /^Pss:/ { pss += $2 }
                END { printf "VProt VMAs %d, RSS %d KiB, PSS %d KiB\n", count, rss, pss; exit !count }' \
                "/proc/$view_pid/smaps" | tee "$out/vprot-smaps.txt"
        fi
        break
    fi
    sleep .08
done
wait "$pid"
test -s "$out/vprot-smaps.txt"
timeout 20 wineserver -w
