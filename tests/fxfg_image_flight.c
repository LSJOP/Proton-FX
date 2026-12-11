#include "FXFGImageFlight.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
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
    puts("source failure, cut, timeout, late callback and single delivery passed");
}
