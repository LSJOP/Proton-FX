#include "FXFGFrameGate.h"
#include <assert.h>
#include <stdio.h>

static FXFGSceneInterval fixture(uint64_t frame, uint64_t generation) {
    const FXFGStream stream = {1, 2, 3, generation};
    return (FXFGSceneInterval){
        .previousColor = {stream, frame - 1, frame + 20, 1920, 1080},
        .currentColor = {stream, frame, frame + 21, 1920, 1080},
        .depth = {stream, frame, 13, 1280, 720},
        .motion = {stream, frame, 14, 1280, 720},
        .orderedQueue = 7, .previousPresentation = 1.0, .currentPresentation = 1.25,
        .readyAt = 1.01, .nearPlane = 0.1f, .farPlane = 1000, .verticalFOV = 60,
        .aspectRatio = 16.0f / 9, .motionScaleX = 1, .motionScaleY = 1,
        .engineInputs = true, .orderedTextureAccess = true, .normalizedDepth = true,
        .motionCurrentToPrevious = true,
    };
}

int main(void) {
    FXFGFrameGate gate = {0};
    FXFGSceneInterval input = fixture(2, 1);
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGSeedHistory);
    fxfg_frame_encoded(&gate, &input);
    input = fixture(3, 1);
    FXFGFrameDecision decision = fxfg_frame_plan(&gate, &input);
    assert(decision.disposition == FXFGInterpolate);
    assert(decision.generatedAt == 1.125 && decision.realAt == 1.25);
    FXFGSceneInterval aliases = input;
    aliases.previousColor.allocation += 1000;
    assert(fxfg_frame_plan(&gate, &aliases).disposition != FXFGInterpolate);
    input.motion.frame = 2;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockMismatchedFrame);
    input = fixture(4, 1);
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGSeedHistory);
    fxfg_frame_encoded(&gate, &input);

    input = fixture(5, 1);
    input.depth.stream.swapchain++;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockMismatchedFrame);
    input = fixture(5, 2);
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGSeedHistory);
    fxfg_frame_encoded(&gate, &input);
    input = fixture(6, 2);
    input.orderedQueue++;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGSeedHistory);

    input = fixture(6, 2);
    input.readyAt = 1.125;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockMissedDeadline);
    input = fixture(7, 3);
    input.motion.allocation = input.depth.allocation;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockMissingProvenance);
    input = fixture(7, 3);
    input.engineInputs = false;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockMissingProvenance);
    input = fixture(7, 3);
    input.motionCurrentToPrevious = false;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockInvalidMetadata);
    input = fixture(7, 3);
    input.nearPlane = 0;
    assert(fxfg_frame_plan(&gate, &input).disposition == FXFGStockInvalidMetadata);
    assert(gate.lastFrame == 0);
    puts("PASS: provenance, frame pairing, generation/queue reset, midpoint and fallback");
    return 0;
}
