#ifndef FXFG_TRACE_STALL_H
#define FXFG_TRACE_STALL_H

#include <math.h>

typedef struct {
    unsigned stable, sourceLow, feedbackLow;
    int captured;
} FXFGTraceStall;

// Select a diagnostic ring export only. Host totals do not establish game
// identity or causality; use the exact layer and per-stage trace for diagnosis.
static inline const char *fxfg_trace_stall_step(FXFGTraceStall *state,
                                                double seconds, double source,
                                                double real) {
    if (state->captured) return 0;
    if (!isfinite(seconds) || seconds < 1 || seconds > 2) {
        *state = (FXFGTraceStall){0};
        return 0;
    }
    source /= seconds;
    real /= seconds;
    if (state->stable < 5) {
        state->stable = source >= 30 && real >= 30 ? state->stable + 1 : 0;
        return 0;
    }

    state->sourceLow = source < 5 ? state->sourceLow + 1 : 0;
    state->feedbackLow = source >= 30 && real < .35 * source ? state->feedbackLow + 1 : 0;
    if (state->sourceLow >= 3 || state->feedbackLow >= 3) {
        state->captured = 1;
        return state->sourceLow >= 3 ? "sustained_source_submission_stall" :
                                      "sustained_real_feedback_stall_with_source";
    }
    return 0;
}

#endif
