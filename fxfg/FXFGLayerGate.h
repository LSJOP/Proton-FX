#ifndef FXFG_LAYER_GATE_H
#define FXFG_LAYER_GATE_H
#include <stdbool.h>
#include <stdint.h>
#include <math.h>

typedef struct { uint64_t layer, lastSequence; } FXFGLayerGate;

static inline bool fxfg_layer_gate_live(uint64_t layer, uint64_t uniqueLayer,
                                        bool visible, bool foreground,
                                        double observed, double now) {
    return layer && layer == uniqueLayer && visible && foreground &&
        isfinite(observed) && observed > 0 && isfinite(now) &&
        now >= observed && now - observed <= .75;
}

static inline bool fxfg_layer_gate_admit(FXFGLayerGate *gate, uint64_t layer,
                                         uint64_t proof, uint64_t current,
                                         bool live) {
    if (gate->layer || !layer || !live || proof <= 1 ||
        proof <= gate->lastSequence || proof > current || current - proof > 4)
        return false;
    gate->layer = layer;
    gate->lastSequence = proof;
    return true;
}

static inline void fxfg_layer_gate_revoke(FXFGLayerGate *gate, uint64_t current) {
    gate->layer = 0;
    if (current > gate->lastSequence) gate->lastSequence = current;
}

static inline bool fxfg_layer_gate_fail(FXFGLayerGate *gate, uint64_t expected,
                                       uint64_t current) {
    if (!gate->layer || !expected || gate->lastSequence != expected) return false;
    fxfg_layer_gate_revoke(gate, current);
    return true;
}

static inline bool fxfg_layer_gate_keep(FXFGLayerGate *gate, bool live, uint64_t current) {
    if (gate->layer && !live) fxfg_layer_gate_revoke(gate, current);
    return gate->layer != 0;
}
#endif
