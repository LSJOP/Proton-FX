#include "FXFGVTGrid.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

int main(void) {
    FXFGVTGridCalibration c={1920,1080,120,68,8,8,16,16,42,true};
    FXFGVTGridPlan p;
    assert(fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,68,1600,900,&p));
    assert(fabsf(p.vectorScale[0]*24-20)<1e-5f);
    assert(fabsf(p.vectorScale[1]*8-(20.f/3.f))<1e-5f);
    assert(p.geometry[3]==16); // not 1080/68
    assert(fxfg_vt_grid_plan(c,(FXFGColorViewport){64,60,1792,960},
        1920,1080,120,68,896,480,&p));
    assert(p.vectorScale[0]==.5f && p.vectorScale[1]==.5f);
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1921,1080},
        1920,1080,120,68,1600,900,&p));
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,67,1600,900,&p));
    c.centerY=9;
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,68,1600,900,&p));
    c.centerY=8;c.verifiedBackwardColorPixels=false;
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,68,1600,900,&p));
    c.verifiedBackwardColorPixels=true;c.calibration=0;
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,68,1600,900,&p));
    c.calibration=1;c.stepY=NAN;
    assert(!fxfg_vt_grid_plan(c,(FXFGColorViewport){0,0,1920,1080},
        1920,1080,120,68,1600,900,&p));
    puts("PASS: explicit grid geometry, partial edge, bounded viewport and motion units");
}
