#include "FXFGImageFlight.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    assert(!fxfg_image_adjacent(0,1) && fxfg_image_adjacent(1,2));
    assert(!fxfg_image_adjacent(2,4) && !fxfg_image_adjacent(4,4));
    assert(!fxfg_image_adjacent(UINT64_MAX,0) && !fxfg_image_adjacent(4,3));
    assert(fxfg_image_interval_valid(.25) && !fxfg_image_interval_valid(.251));
    assert(!fxfg_image_interval_valid(0) && !fxfg_image_interval_valid(NAN));
    FXFGImageFlight flight={0};
    assert(fxfg_image_flight(&flight,false,true,false,false,1,2)==FXFGImageWait);
    assert(fxfg_image_flight(&flight,false,true,false,false,2,2)==FXFGImageOriginal);
    assert(fxfg_image_flight(&flight,true,true,true,false,3,2)==FXFGImageDiscard);
    flight=(FXFGImageFlight){0};
    assert(fxfg_image_flight(&flight,true,false,true,false,1,2)==FXFGImageOriginal);
    flight=(FXFGImageFlight){0};
    assert(fxfg_image_flight(&flight,true,true,true,true,1,2)==FXFGImageOriginal);
    flight=(FXFGImageFlight){0};
    assert(fxfg_image_flight(&flight,true,true,true,false,1,2)==FXFGImageGenerate);
    assert(fxfg_image_flight(&flight,false,true,false,false,3,2)==FXFGImageDiscard);
    const double dt=1.0/60.0, now=20;
    FXFGImagePlayout base=fxfg_image_playout(now,0,dt,false);
    FXFGImagePlayout hd=fxfg_image_playout(now,0,dt,true);
    assert(fabs(hd.midpoint-base.midpoint-dt/2)<1e-12);
    assert(fabs(hd.original-base.original-dt/2)<1e-12);
    assert(fabs(hd.original-hd.midpoint-dt/2)<1e-12);
    assert(base.submitBy==base.midpoint && hd.midpoint<hd.submitBy && hd.submitBy<hd.original);
    for (unsigned i=1;i<180;++i) {
        // Also exercise faster and slower arrivals; no source FPS is forced.
        const double arrival=now+i*dt*(i<90 ? .9 : 1.12);
        FXFGImagePlayout next=fxfg_image_playout(arrival,hd.original,dt,true);
        assert(next.original>hd.original && next.original<=arrival+3*dt);
        assert(next.midpoint>hd.midpoint && next.submitBy<next.original);
        hd=next;
    }
    FXFGImagePlayout resumed=fxfg_image_playout(now+60,hd.original,dt,true);
    assert(fabs(resumed.original-now-60-1.75*dt)<1e-12);
    puts("image flight and bounded 1080p playout passed");
}
