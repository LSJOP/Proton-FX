#include "FXFGInputContract.h"
#include <math.h>

bool fxfg_input_interval(const FXFGSceneInterval *source,
                         FXFGTextureStamp motion, FXFGInputEvidence e,
                         FXFGSceneInterval *result) {
    if (!source || !result || !e.verifiedDepthAndProjection || !e.verifiedViewport ||
        !e.continuousScene || !e.hudSafePair || !e.motionJitterCompatible) return false;
    FXFGColorViewport v = e.viewport;
    const FXFGTextureStamp color = source->currentColor;
    if (!isfinite(v.x) || !isfinite(v.y) || !isfinite(v.width) || !isfinite(v.height) ||
        v.x < 0 || v.y < 0 || v.width < 1 || v.height < 1 ||
        (double)v.x + v.width > color.width || (double)v.y + v.height > color.height ||
        motion.width != source->depth.width || motion.height != source->depth.height)
        return false;
    FXFGSceneInterval next = *source;
    next.motion = motion;
    next.engineInputs = false;
    next.verifiedDerivedMotion = true;
    next.motionCurrentToPrevious = true;
    // GPU adapter converts color pixels to depth/render pixels; MetalFX sees pixel units.
    next.motionScaleX = next.motionScaleY = 1.0f;
    FXFGFrameGate scratch = {0};
    if (fxfg_frame_plan(&scratch, &next).disposition != FXFGSeedHistory) return false;
    *result = next;
    return true;
}
