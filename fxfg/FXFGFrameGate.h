#ifndef FXFG_FRAME_GATE_H
#define FXFG_FRAME_GATE_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint64_t context, swapchain, layer, generation;
} FXFGStream;

typedef struct {
    FXFGStream stream;
    uint64_t frame, allocation; // monotonic Present serial; nonreusable allocation token
    uint32_t width, height;
} FXFGTextureStamp;

typedef struct {
    FXFGTextureStamp previousColor, currentColor, depth, motion;
    uint64_t orderedQueue; // bound producer/consumer Metal queue, not a process-global guess
    double previousPresentation, currentPresentation, readyAt;
    float sampleDelta; // actual render interval; zero only for legacy/standalone callers
    float nearPlane, farPlane, verticalFOV, aspectRatio, jitterX, jitterY;
    float motionScaleX, motionScaleY;
    bool engineInputs, orderedTextureAccess, normalizedDepth, motionCurrentToPrevious;
    bool reversedDepth;
    bool verifiedDerivedMotion; // real depth/projection plus provenance-checked GPU-estimated motion
} FXFGSceneInterval;

typedef enum {
    FXFGStockMissingProvenance,
    FXFGStockMismatchedFrame,
    FXFGStockInvalidMetadata,
    FXFGStockMissedDeadline,
    FXFGSeedHistory,
    FXFGInterpolate,
    FXFGStockInputBusy
} FXFGDisposition;

typedef struct {
    FXFGDisposition disposition;
    double generatedAt, realAt;
} FXFGFrameDecision;

typedef struct {
    FXFGStream stream;
    uint64_t queue, lastFrame, lastColorAllocation;
} FXFGFrameGate;

// One gate per presenter. Mutate only on its owner queue. Textures and command buffers
// are never retained here. A positive decision is planning evidence, not a presentation.
FXFGFrameDecision fxfg_frame_plan(FXFGFrameGate *gate, const FXFGSceneInterval *input);
// Call only after the ordered encoder has accepted the frame (or reset on failure).
void fxfg_frame_encoded(FXFGFrameGate *gate, const FXFGSceneInterval *input);
void fxfg_frame_reset(FXFGFrameGate *gate);

#endif
