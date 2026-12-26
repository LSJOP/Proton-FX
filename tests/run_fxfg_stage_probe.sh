#!/bin/bash
# Offline stage diagnosis only. Supply a matching --check host and fresh evidence directory.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:?absolute evidence directory}
host=${2:?absolute DEV host path}
[[ "$out" = /* && "$host" = /* && -f "$host" && ! -e "$out" ]]
mkdir "$out"
ln -s "$host" "$out/libwmtr_fxfg_host.dylib"
python3 - "$out" <<'PY'
from pathlib import Path
import sys
s=Path("fxfg/FXFGInputConvert.metal").read_text()
# Freeze the actual post shader. Strip individual decisions, never change production.
q=s[s.index("#ifdef FXFG_COMPARE_AUDIT"):s.index("#ifndef FXFG_COMPARE_AUDIT")]
assert q.count("fragment half4 fxfg_image_quality(")==1
for mode in ["consensus","boundary","reproject"]:
 v=q.replace("fxfg_image_quality(",mode+"(")
 if mode!="consensus": v=v.replace("bool pan=votes","bool pan=false && votes")
 if mode=="reproject":v=v.replace("if(ambiguous || (cost>.18h && jump>64))","if(ambiguous && false)")
 if mode!="reproject":v=v[:v.index(" // Repair only")]+" return g;\n}\n"
 s+="\n"+v
Path(sys.argv[1],"variants.metal").write_text(s)
PY
variant=()
if [[ ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then variant=(-DFXFG_SPLIT_MATCH); fi
xcrun metal ${variant[@]+"${variant[@]}"} -c "$out/variants.metal" -o "$out/v.air"
xcrun metal -c tests/fxfg_stage_probe.metal -o "$out/d.air"
xcrun metallib "$out/v.air" "$out/d.air" -o "$out/probe.metallib"
xcrun clang -O2 -arch arm64 -mmacosx-version-min=26.0 -fobjc-arc -Wall -Wextra -Werror -Ifxfg \
    -framework AppKit -framework Metal -framework QuartzCore tests/fxfg_stage_probe.m \
    "$host" -Wl,-rpath,"$out" -o "$out/probe"
cd "$out"
./probe "$out/probe.metallib" >metrics.csv
