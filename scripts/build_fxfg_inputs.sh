#!/bin/bash
# Compile an independently usable ARM64 fixture and the vendored GPU kernels.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:?absolute output directory required}
[[ $out == /* ]]
# One shipping profile for both hosted arm64 and the Mac mini fallback.
case ${2:-} in
    --route-b-library) export PROTON_FX_BETA10=tail1121 ;;
    "") ;;
    *) echo "Unknown FXFG build mode" >&2; exit 2 ;;
esac
mkdir -p "$out"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
xcrun --sdk macosx metal -c fxfg/vendor/fg-metal/ffx_opticalflow_v5.metal -o "$scratch/flow.air"
variant=()
if [[ ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then variant=(-DFXFG_LOCAL_ONLY -DFXFG_SPLIT_MATCH); fi
if [[ ${PROTON_FX_BETA10:-} == repair1121 || ${PROTON_FX_BETA10:-} == rebase1121 ]]; then variant=(-DFXFG_LOCAL_ONLY); fi
xcrun --sdk macosx metal ${variant[@]+"${variant[@]}"} -c fxfg/FXFGInputConvert.metal -o "$scratch/convert.air"
inputs=("$scratch/flow.air" "$scratch/convert.air")
if [[ ${PROTON_FX_BETA10:-} == compare1121 || ${PROTON_FX_BETA10:-} == repair1121 || ${PROTON_FX_BETA10:-} == rebase1121 || ${PROTON_FX_BETA10:-} == split1121 || ${PROTON_FX_BETA10:-} == tail1121 ]]; then
    # Compile only the additional instrumented entry point in this unit.
    { head -2 fxfg/FXFGInputConvert.metal; sed -n '/^inline half fxfg_dist/,$p' fxfg/FXFGInputConvert.metal; } > "$scratch/audit.metal"
    xcrun --sdk macosx metal ${variant[@]+"${variant[@]}"} -DFXFG_COMPARE_AUDIT -c "$scratch/audit.metal" -o "$scratch/audit.air"
    inputs+=("$scratch/audit.air")
fi
xcrun --sdk macosx metallib "${inputs[@]}" -o "$out/FXFGInputs.metallib"
if [[ ${2:-} == --route-b-library ]]; then exit 0; fi
xcrun clang -arch arm64 -mmacosx-version-min=26.0 -fobjc-arc -Wall -Wextra -Werror \
    -framework Foundation -framework Metal -framework MetalFX \
    fxfg/FXFGOpticalFlow.m fxfg/FXFGTemporalInput.m fxfg/FXFGInterpolator.m \
    fxfg/FXFGInputContract.c fxfg/FXFGFrameGate.c tests/fxfg_optical_flow.m -o "$out/fxfg_optical_flow"
xcrun clang -arch arm64 -mmacosx-version-min=26.0 -fobjc-arc -Wall -Wextra -Werror \
    -framework Foundation -framework Metal -framework CoreVideo -framework VideoToolbox -framework Vision -framework QuartzCore \
    fxfg/FXFGTrace.m fxfg/FXFGAppleMotion.m fxfg/FXFGVTBridge.m fxfg/FXFGVTGrid.c fxfg/FXFGVTRegistration.m tests/fxfg_apple_motion.m -o "$out/fxfg_apple_motion"
xcrun clang -arch arm64 -mmacosx-version-min=26.0 -fobjc-arc -Wall -Wextra -Werror \
    -framework Foundation -framework Metal fxfg/FXFGDepthSnapshot.m tests/fxfg_depth_snapshot.m -o "$out/fxfg_depth_snapshot"
xcrun lipo "$out/fxfg_depth_snapshot" -verify_arch arm64
xcrun lipo "$out/fxfg_optical_flow" -verify_arch arm64
xcrun lipo "$out/fxfg_apple_motion" -verify_arch arm64
cp fxfg/vendor/fg-metal/LICENSE "$out/FG-Metal-LICENSE.txt"
cp fxfg/vendor/fg-metal/README.md "$out/FG-Metal-SOURCE.md"
cp fxfg/vendor/fg-metal/ffx_opticalflow_v5.metal "$out/ffx_opticalflow_v5.metal"
