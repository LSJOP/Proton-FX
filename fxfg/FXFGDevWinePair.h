#ifndef FXFG_DEV_WINE_PAIR_H
#define FXFG_DEV_WINE_PAIR_H

#include "FXFGDevDXMTProbe.h"

/* Independent private companion slot; never a WineMetal/WMTR index. */
#define FXFG_WINE_PAIR_MAGIC UINT64_C(0x4658464750444531)
#define FXFG_WINE_PAIR_ACK   UINT64_C(0x4658464741434b31)
#define FXFG_WINE_PAIR_EXPORT "fxfg_dev_dxmt_event_v1"
enum { FXFG_WINE_PAIR_ABI = 1, FXFG_WINE_PAIR_HELLO = 0 };

struct fxfg_wine_pair_request {
    uint64_t magic, ack;
    uint32_t abi, call;
    uint32_t xid, reserved;
    uint64_t hwnd, view, layer;
};

static inline bool fxfg_wine_pair_request_valid(const struct fxfg_wine_pair_request *r)
{
    if (!r || r->magic != FXFG_WINE_PAIR_MAGIC || r->ack || r->abi != FXFG_WINE_PAIR_ABI || r->reserved)
        return false;
    if (r->call == FXFG_WINE_PAIR_HELLO) return !r->xid && !r->hwnd && !r->view && !r->layer;
    return (r->call == 72 || r->call == 73) && r->xid && r->hwnd && r->hwnd <= UINT32_MAX
           && r->view && r->layer;
}

static inline struct fxfg_wine_pair_request
fxfg_wine_pair_make(unsigned call, const struct fxfg_dxmt_provenance *probe)
{
    struct fxfg_wine_pair_request r = {FXFG_WINE_PAIR_MAGIC, 0, FXFG_WINE_PAIR_ABI, call, 0, 0, 0, 0, 0};
    if (probe) {
        r.xid = probe->xid;
        r.hwnd = probe->hwnd;
        r.view = probe->view;
        r.layer = probe->layer;
    }
    return r;
}

typedef uint32_t (*fxfg_wine_pair_dispatch)(struct fxfg_wine_pair_request *);

static inline bool
fxfg_wine_pair_send(fxfg_wine_pair_dispatch send, unsigned call, const struct fxfg_dxmt_provenance *probe)
{
    struct fxfg_wine_pair_request r = fxfg_wine_pair_make(call, probe);
    return send && fxfg_wine_pair_request_valid(&r) && !send(&r) && r.ack == FXFG_WINE_PAIR_ACK;
}

#endif
