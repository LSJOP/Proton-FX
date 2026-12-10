#include "FXFGVTGrid.h"
#include <math.h>

static bool axis(uint32_t color,uint32_t grid,float center,float step,float origin,float span) {
    if (!color || !grid || !isfinite(center) || !isfinite(step) ||
        !isfinite(origin) || !isfinite(span) || step<1 || origin<0 ||
        span<1 || (double)origin+span>color) return false;
    const double coverMin=center-(double)step*.5;
    const double coverMax=center+((double)grid-.5)*step;
    // Each calibrated edge can be partial, but not a guessed multi-cell pad.
    return coverMin<=origin && coverMax>=(double)origin+span &&
        coverMin>=-(double)step && coverMax<=(double)color+step;
}

bool fxfg_vt_grid_plan(FXFGVTGridCalibration c,FXFGColorViewport v,
 uint32_t currentW,uint32_t currentH,uint32_t fieldW,uint32_t fieldH,
 uint32_t depthW,uint32_t depthH,FXFGVTGridPlan *out) {
    if (!out || !c.calibration || !c.verifiedBackwardColorPixels ||
        !depthW || !depthH || depthW>8192 || depthH>8192 ||
        currentW!=c.colorWidth || currentH!=c.colorHeight ||
        fieldW!=c.gridWidth || fieldH!=c.gridHeight ||
        !axis(currentW,fieldW,c.centerX,c.stepX,v.x,v.width) ||
        !axis(currentH,fieldH,c.centerY,c.stepY,v.y,v.height))
        return false;
    *out=(FXFGVTGridPlan){v,{c.centerX,c.centerY,c.stepX,c.stepY},
        {(float)depthW/v.width,(float)depthH/v.height}};
    return true;
}
