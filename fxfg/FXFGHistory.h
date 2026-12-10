#ifndef FXFG_HISTORY_H
#define FXFG_HISTORY_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint64_t serial;
    unsigned slot;
    bool hasPrevious;
} FXFGColorLoan;

typedef struct {
    uint64_t serial, inFlight;
    unsigned previous;
    bool valid;
} FXFGColorHistory;

// Call only while holding the layer loan. Completions and acquisition are
// ordered by that loan, not by callback arrival or texture pointer identity.
static inline bool fxfg_history_borrow(FXFGColorHistory *h, FXFGColorLoan *loan) {
    if (h->inFlight || h->serial == UINT64_MAX) return false;
    h->inFlight = ++h->serial;
    *loan = (FXFGColorLoan){.serial=h->serial, .slot=h->valid ? 1 - h->previous : 0,
                            .hasPrevious=h->valid};
    return true;
}

static inline bool fxfg_history_finish(FXFGColorHistory *h, FXFGColorLoan loan, bool completed) {
    if (!h->inFlight || h->inFlight != loan.serial || loan.slot > 1 ||
        (h->valid && loan.slot == h->previous)) return false;
    h->inFlight = 0;
    h->valid = completed;
    if (completed) h->previous = loan.slot;
    return true;
}
#endif
