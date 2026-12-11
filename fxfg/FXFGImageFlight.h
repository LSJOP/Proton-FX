#ifndef FXFG_IMAGE_FLIGHT_H
#define FXFG_IMAGE_FLIGHT_H
#include <stdbool.h>
#include <math.h>
typedef enum { FXFGImageWait, FXFGImageOriginal, FXFGImageGenerate, FXFGImageDiscard } FXFGImageAction;
typedef struct { bool delivered; } FXFGImageFlight;
// Serialized by the encoding owner. Timeout and provider completion may race.
static inline FXFGImageAction fxfg_image_flight(FXFGImageFlight *flight, bool providerReturned,
    bool sourceOK, bool motionOK, bool cut, double now, double deadline) {
    if (flight->delivered) return FXFGImageDiscard;
    if (!providerReturned && sourceOK && isfinite(now) && now < deadline) return FXFGImageWait;
    flight->delivered = true;
    return sourceOK && motionOK && !cut && isfinite(now) && now < deadline
        ? FXFGImageGenerate : FXFGImageOriginal;
}
#endif
