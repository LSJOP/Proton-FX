#ifndef FXFG_IMAGE_FLIGHT_H
#define FXFG_IMAGE_FLIGHT_H
#include <stdbool.h>
#include <math.h>
#include <stdint.h>

// A refused pair, including the first pair across a pause, cannot join two histories.
static inline bool fxfg_image_adjacent(uint64_t encoded, uint64_t current) {
    return encoded && current > encoded && current - encoded == 1;
}
static inline bool fxfg_image_interval_valid(double delta) {
    return isfinite(delta) && delta > 0 && delta <= .25;
}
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

typedef struct {
    double midpoint, submitBy, original;
} FXFGImagePlayout;

// Keep one 120 Hz refresh of headroom for the measured 1080p drawable
// wait. Shift the whole pair, not just its midpoint deadline: the
// source interval, original ordering, and 3-interval latency bound remain.
static inline FXFGImagePlayout fxfg_image_playout(double now, double previous,
                                                   double interval, bool fullHD) {
    const double lead = (fullHD ? 1.75 : 1.25) * interval;
    const double original = fmin(now + 3 * interval, fmax(now + lead, previous + interval));
    const double midpoint = original - interval / 2;
    return (FXFGImagePlayout){midpoint, midpoint + (fullHD ? interval / 4 : 0), original};
}
#endif
