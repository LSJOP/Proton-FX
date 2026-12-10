#ifndef FXFG_INPUT_CONTRACT_H
#define FXFG_INPUT_CONTRACT_H
#include "FXFGFrameGate.h"

// Color pixel-boundary rectangle corresponding to the full depth viewport.
// Both axes are upper-left-origin, positive right/down. No reprojection is inferred.
typedef struct { float x, y, width, height; } FXFGColorViewport;
typedef struct {
    FXFGColorViewport viewport;
    bool verifiedDepthAndProjection;
    bool verifiedViewport;
    bool continuousScene; // producer evidence; unknown/cut/transition => false
    bool motionJitterCompatible; // no unaccounted jitter delta between frames
    bool hudSafePair; // pre-HUD or independently verified; never inferred from size
} FXFGInputEvidence;

typedef enum {
    FXFGInputEngine = 1,
    FXFGInputFGMetal,
    FXFGInputCalibratedExternal
} FXFGInputRoute;

// IDs come from explicit GPU producer/consumer evidence, not from
// dimensions, view names or a synthetic counter. Configuration changes
// whenever the camera convention, viewport mapping or provider changes.
typedef struct {
    FXFGInputEvidence images;
    FXFGTextureStamp projectionColor, motionHistory;
    uint64_t colorPass, depthPass, projectionPass, motionPass, configuration;
    bool motionCalibrationVerified;
} FXFGInputBinding;

FXFGFrameDecision fxfg_input_prepare(const FXFGSceneInterval *source,
                                    FXFGTextureStamp motion, FXFGInputBinding binding,
                                    FXFGInputRoute route, FXFGSceneInterval *prepared);

bool fxfg_input_interval(const FXFGSceneInterval *source,
                         FXFGTextureStamp derivedMotion, FXFGInputEvidence evidence,
                         FXFGSceneInterval *result);
#endif
