#include "FXFGInputContract.h"
#include <math.h>

static bool image_evidence(const FXFGSceneInterval *source,
                           FXFGTextureStamp motion, FXFGInputEvidence e) {
    if (!source || !e.verifiedDepthAndProjection || !e.verifiedViewport ||
        !e.continuousScene || !e.hudSafePair || !e.motionJitterCompatible) return false;
    FXFGColorViewport v = e.viewport;
    const FXFGTextureStamp color = source->currentColor;
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.width) && isfinite(v.height) &&
        v.x >= 0 && v.y >= 0 && v.width >= 1 && v.height >= 1 &&
        (double)v.x + v.width <= color.width && (double)v.y + v.height <= color.height &&
        motion.width == source->depth.width && motion.height == source->depth.height;
}

static bool exact_stamp(FXFGTextureStamp a, FXFGTextureStamp b) {
    return a.stream.context == b.stream.context &&
        a.stream.swapchain == b.stream.swapchain && a.stream.layer == b.stream.layer &&
        a.stream.generation == b.stream.generation && a.frame == b.frame &&
        a.allocation == b.allocation && a.width == b.width && a.height == b.height;
}

FXFGFrameDecision fxfg_input_prepare(const FXFGSceneInterval *source,
                                    FXFGTextureStamp motion, FXFGInputBinding b,
                                    FXFGInputRoute route, FXFGSceneInterval *prepared) {
    FXFGFrameDecision missing = {.disposition = FXFGStockMissingProvenance};
    if (!source || !prepared || !image_evidence(source, motion, b.images) ||
        !b.colorPass || !b.depthPass || !b.projectionPass || !b.configuration ||
        !b.motionCalibrationVerified) return missing;
    if (!exact_stamp(source->currentColor, b.projectionColor))
        return (FXFGFrameDecision){.disposition = FXFGStockMismatchedFrame};

    FXFGSceneInterval n = *source;
    n.motion = motion;
    switch (route) {
    case FXFGInputEngine:
    case FXFGInputCalibratedExternal:
        if (!b.motionPass || !exact_stamp(motion, source->motion)) return missing;
        if (!exact_stamp(b.motionHistory, source->previousColor))
            return (FXFGFrameDecision){.disposition = FXFGStockMismatchedFrame};
        if (route == FXFGInputEngine) {
            if (!source->engineInputs || source->verifiedDerivedMotion) return missing;
        } else {
            if (source->engineInputs || source->motionScaleX != 1 || source->motionScaleY != 1)
                return missing;
            n.verifiedDerivedMotion = true;
        }
        break;
    case FXFGInputFGMetal:
        // The bridge creates motion from this exact pair, not a delayed estimate.
        n.engineInputs = false;
        n.verifiedDerivedMotion = true;
        n.motionCurrentToPrevious = true;
        n.motionScaleX = n.motionScaleY = 1;
        break;
    default:
        return missing;
    }

    FXFGFrameGate scratch = {0};
    FXFGFrameDecision d = fxfg_frame_plan(&scratch, &n);
    if (d.disposition == FXFGSeedHistory) *prepared = n;
    return d;
}

bool fxfg_input_interval(const FXFGSceneInterval *source,
                         FXFGTextureStamp motion, FXFGInputEvidence e,
                         FXFGSceneInterval *result) {
    if (!result || !image_evidence(source, motion, e)) return false;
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
