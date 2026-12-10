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

bool fxfg_input_interval(const FXFGSceneInterval *source,
                         FXFGTextureStamp derivedMotion, FXFGInputEvidence evidence,
                         FXFGSceneInterval *result);
#endif
