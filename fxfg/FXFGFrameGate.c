#include "FXFGFrameGate.h"
#include <math.h>

static bool same_stream(FXFGStream a, FXFGStream b) {
    return a.context == b.context && a.swapchain == b.swapchain && a.layer == b.layer &&
           a.generation == b.generation;
}

static bool same_size(FXFGTextureStamp a, FXFGTextureStamp b) {
    return a.width && a.height && a.width == b.width && a.height == b.height;
}

static bool owns_separate_allocations(const FXFGSceneInterval *i) {
    const uint64_t ids[] = {i->previousColor.allocation, i->currentColor.allocation,
                            i->depth.allocation, i->motion.allocation};
    for (unsigned a = 0; a < 4; ++a) {
        if (!ids[a]) return false;
        for (unsigned b = 0; b < a; ++b)
            if (ids[a] == ids[b]) return false;
    }
    return true;
}

void fxfg_frame_reset(FXFGFrameGate *gate) {
    if (gate) *gate = (FXFGFrameGate){0};
}

static FXFGFrameDecision fallback(FXFGFrameGate *gate, FXFGDisposition code) {
    fxfg_frame_reset(gate);
    return (FXFGFrameDecision){.disposition = code};
}

FXFGFrameDecision fxfg_frame_plan(FXFGFrameGate *gate, const FXFGSceneInterval *i) {
    if (!gate || !i || !i->orderedQueue || (!i->engineInputs && !i->verifiedDerivedMotion) || !i->orderedTextureAccess ||
        !owns_separate_allocations(i))
        return fallback(gate, FXFGStockMissingProvenance);

    const FXFGTextureStamp now = i->currentColor;
    const FXFGTextureStamp prev = i->previousColor;
    if (!now.stream.context || !now.stream.swapchain || !now.stream.layer ||
        !now.stream.generation || now.frame < 2 || prev.frame != now.frame - 1 ||
        i->depth.frame != now.frame || i->motion.frame != now.frame ||
        !same_stream(now.stream, prev.stream) || !same_stream(now.stream, i->depth.stream) ||
        !same_stream(now.stream, i->motion.stream))
        return fallback(gate, FXFGStockMismatchedFrame);

    if (!same_size(now, prev) || !same_size(i->depth, i->motion) ||
        !i->normalizedDepth || !i->motionCurrentToPrevious ||
        !isfinite(i->sampleDelta) || i->sampleDelta < 0 || i->sampleDelta > .25f ||
        !isfinite(i->nearPlane) || i->nearPlane <= 0 ||
        !isfinite(i->farPlane) || i->farPlane <= i->nearPlane ||
        !isfinite(i->verticalFOV) || i->verticalFOV <= 0 || i->verticalFOV >= 180 ||
        !isfinite(i->aspectRatio) || i->aspectRatio <= 0 ||
        !isfinite(i->jitterX) || !isfinite(i->jitterY) ||
        !isfinite(i->motionScaleX) || !i->motionScaleX ||
        !isfinite(i->motionScaleY) || !i->motionScaleY)
        return fallback(gate, FXFGStockInvalidMetadata);

    if (!isfinite(i->previousPresentation) || !isfinite(i->currentPresentation) ||
        !isfinite(i->readyAt) || i->previousPresentation <= 0 ||
        i->currentPresentation <= i->previousPresentation || i->readyAt < 0)
        return fallback(gate, FXFGStockInvalidMetadata);

    const double half = i->previousPresentation +
                        (i->currentPresentation - i->previousPresentation) * 0.5;
    if (!(half > i->previousPresentation && half < i->currentPresentation) ||
        i->readyAt >= half)
        return fallback(gate, FXFGStockMissedDeadline);

    if (gate->queue != i->orderedQueue || gate->lastFrame != prev.frame ||
        gate->lastColorAllocation != prev.allocation ||
        !same_stream(gate->stream, now.stream)) {
        fxfg_frame_reset(gate);
        return (FXFGFrameDecision){.disposition = FXFGSeedHistory, .realAt = i->currentPresentation};
    }
    return (FXFGFrameDecision){.disposition = FXFGInterpolate, .generatedAt = half,
                               .realAt = i->currentPresentation};
}

void fxfg_frame_encoded(FXFGFrameGate *gate, const FXFGSceneInterval *i) {
    const FXFGFrameDecision decision = fxfg_frame_plan(gate, i);
    if (decision.disposition == FXFGInterpolate || decision.disposition == FXFGSeedHistory) {
        gate->stream = i->currentColor.stream;
        gate->queue = i->orderedQueue;
        gate->lastFrame = i->currentColor.frame;
        gate->lastColorAllocation = i->currentColor.allocation;
    }
}
