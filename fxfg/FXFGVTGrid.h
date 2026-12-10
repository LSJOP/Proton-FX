#ifndef FXFG_VT_GRID_H
#define FXFG_VT_GRID_H
#include "FXFGInputContract.h"

typedef struct {
    uint32_t colorWidth,colorHeight,gridWidth,gridHeight;
    float centerX,centerY,stepX,stepY;
    uint64_t calibration;
    bool verifiedBackwardColorPixels;
} FXFGVTGridCalibration;

typedef struct {
    FXFGColorViewport viewport;   // float4, color pixel boundaries
    float geometry[4];           // first block center x/y, then block spacing x/y in pixels
    float vectorScale[2];        // color pixel vectors to depth-grid pixel vectors
} FXFGVTGridPlan;

// Only an explicitly calibrated field can be registered. Never guess the
// origin from a quotient of widths (1080/68 doesn't represent 16px blocks).
// Depth and color geometry refer to an actual same-frame scene read.
bool fxfg_vt_grid_plan(FXFGVTGridCalibration c, FXFGColorViewport viewport,
   uint32_t currentWidth, uint32_t currentHeight, uint32_t fieldWidth,
   uint32_t fieldHeight, uint32_t depthWidth, uint32_t depthHeight, FXFGVTGridPlan *out);
#endif
