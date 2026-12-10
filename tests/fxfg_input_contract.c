#include "FXFGInputContract.h"
#include <assert.h>
#include <math.h>

int main(void) {
    FXFGStream stream = {1, 2, 3, 4};
    FXFGSceneInterval source = {
        .previousColor = {stream, 9, 101, 1472, 960},
        .currentColor = {stream, 10, 102, 1472, 960},
        .depth = {stream, 10, 103, 736, 480},
        .orderedQueue = 55, .orderedTextureAccess = true, .normalizedDepth = true,
        .previousPresentation = 1, .currentPresentation = 1.02, .readyAt = 1.005,
        .nearPlane = .1f, .farPlane = 99, .verticalFOV = 50, .aspectRatio = 1472.f/960.f
    };
    FXFGTextureStamp motion = {stream, 10, 104, 736, 480};
    FXFGInputEvidence e = {.viewport = {0,0,1472,960}, .verifiedDepthAndProjection = true,
        .verifiedViewport = true, .continuousScene = true, .motionJitterCompatible = true, .hudSafePair = true};
    FXFGSceneInterval result = {0};
    assert(fxfg_input_interval(&source, motion, e, &result));
    assert(result.motionCurrentToPrevious && result.verifiedDerivedMotion && !result.engineInputs);
    assert(result.motionScaleX == 1 && result.motionScaleY == 1);
    FXFGFrameGate gate = {0};
    assert(fxfg_frame_plan(&gate, &result).disposition == FXFGSeedHistory);
    fxfg_frame_encoded(&gate, &result);
    source.previousColor = source.currentColor;
    source.currentColor.allocation = 105;
    ++source.currentColor.frame; ++source.depth.frame; ++motion.frame;
    assert(fxfg_input_interval(&source, motion, e, &result));
    assert(fxfg_frame_plan(&gate, &result).disposition == FXFGInterpolate);
    e.continuousScene = false; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.continuousScene = true;
    e.hudSafePair = false; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.hudSafePair = true;
    e.verifiedDepthAndProjection = false; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.verifiedDepthAndProjection = true;
    e.motionJitterCompatible = false; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.motionJitterCompatible = true;
    e.viewport.x = 1; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.viewport.x = NAN; assert(!fxfg_input_interval(&source, motion, e, &result));
    e.viewport = (FXFGColorViewport){16,12,1440,936};
    assert(fxfg_input_interval(&source, motion, e, &result));
    ++motion.width; assert(!fxfg_input_interval(&source, motion, e, &result));
    --motion.width; motion.allocation = source.depth.allocation;
    assert(!fxfg_input_interval(&source, motion, e, &result));
    motion.allocation = 104; --motion.frame; assert(!fxfg_input_interval(&source, motion, e, &result));
    ++motion.frame; source.nearPlane = 0; assert(!fxfg_input_interval(&source, motion, e, &result));
}
