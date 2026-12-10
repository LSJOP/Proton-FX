#include "FXFGInputContract.h"
#include <assert.h>
#include <math.h>

static void check_presenter_offer(void) {
    const FXFGStream stream = {21,22,23,24};
    FXFGSceneInterval i = {
        .previousColor={stream,101,200,1920,1080}, .currentColor={stream,102,201,1920,1080},
        .depth={stream,102,202,1600,900}, .motion={stream,102,203,1600,900},
        .orderedQueue=31, .orderedTextureAccess=true,
        .previousPresentation=11, .currentPresentation=11.02, .readyAt=11.004,
        .nearPlane=.25f, .farPlane=170, .verticalFOV=72, .aspectRatio=16.f/9.f,
        .motionScaleX=2, .motionScaleY=2, .normalizedDepth=true, .motionCurrentToPrevious=true,
        .engineInputs=true
    };
    FXFGInputBinding b = {
        .images={.viewport={0,0,1920,1080}, .verifiedDepthAndProjection=true,
            .verifiedViewport=true, .continuousScene=true, .motionJitterCompatible=true, .hudSafePair=true},
        .projectionColor=i.currentColor, .motionHistory=i.previousColor, .colorPass=7, .depthPass=8, .projectionPass=9, .motionPass=10,
        .configuration=11, .motionCalibrationVerified=true
    };
    FXFGSceneInterval out = {0};
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGSeedHistory);
    assert(out.engineInputs && !out.verifiedDerivedMotion && out.motionScaleX == 2);
    b.projectionColor.frame--;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMismatchedFrame);
    b.projectionColor=i.currentColor;
    b.motionHistory.allocation++; // stale Apple callback even though frame number agrees
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMismatchedFrame);
    b.motionHistory=i.previousColor;
    i.motion.stream.generation++;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMismatchedFrame);
    i.motion.stream=stream;
    i.readyAt=11.011;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMissedDeadline);
    i.readyAt=11.004;
    b.images.hudSafePair=false;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMissingProvenance);
    b.images.hudSafePair=true; b.images.continuousScene=false;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputFGMetal,&out).disposition == FXFGStockMissingProvenance);
    b.images.continuousScene=true; b.motionPass=0;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputEngine,&out).disposition == FXFGStockMissingProvenance);
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputFGMetal,&out).disposition == FXFGSeedHistory);
    assert(!out.engineInputs && out.verifiedDerivedMotion && out.motionScaleX == 1 && out.motionScaleY == 1);
    b.motionPass=10;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputCalibratedExternal,&out).disposition == FXFGStockMissingProvenance);
    i.engineInputs=false;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputCalibratedExternal,&out).disposition == FXFGStockMissingProvenance);
    i.motionScaleX=i.motionScaleY=1;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputCalibratedExternal,&out).disposition == FXFGSeedHistory);
    assert(out.verifiedDerivedMotion && !out.engineInputs);
    b.motionCalibrationVerified=false;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputCalibratedExternal,&out).disposition == FXFGStockMissingProvenance);
    b.motionCalibrationVerified=true; b.projectionPass=0;
    assert(fxfg_input_prepare(&i,i.motion,b,FXFGInputFGMetal,&out).disposition == FXFGStockMissingProvenance);
}

int main(void) {
    check_presenter_offer();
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
