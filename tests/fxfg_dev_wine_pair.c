#include "FXFGDevDXMTCompanion.h"
#include <stdlib.h>
#include <stdio.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); return EXIT_FAILURE; } } while (0)
#ifdef __cplusplus
static_assert(sizeof(struct fxfg_wine_pair_request) == 56, "same PE and Unix layout");
#else
_Static_assert(sizeof(struct fxfg_wine_pair_request) == 56, "same PE and Unix layout");
#endif
static unsigned checked;
static uint32_t matched(struct fxfg_wine_pair_request *r)
{
    if (!fxfg_wine_pair_request_valid(r)) return 1;
    ++checked;
    r->ack = FXFG_WINE_PAIR_ACK;
    return 0;
}
static uint32_t incompatible(struct fxfg_wine_pair_request *r)
{
    r->ack = FXFG_WINE_PAIR_ACK + 1;
    return 0;
}

static unsigned stock_create_calls, stock_release_calls;

static uint64_t create_stock_then_observe(fxfg_wine_pair_dispatch dispatch,
                                          struct fxfg_dxmt_provenance *saved)
{
    ++stock_create_calls; // represents existing, independent WMT call 72
    struct fxfg_dxmt_window own = {13, 19, 31};
    if (fxfg_dxmt_capture_create(saved, 13, own, own, 7, 89, 101) == FXFG_DXMT_EXACT)
        (void)fxfg_wine_pair_send(dispatch, 72, saved);
    return 89;  // diagnostic status never becomes the graphics result
}

static void observe_then_release_stock(fxfg_wine_pair_dispatch dispatch,
                                       struct fxfg_dxmt_provenance *saved)
{
    (void)fxfg_wine_pair_send(dispatch, 73, saved);
    fxfg_dxmt_capture_release(saved);
    ++stock_release_calls; // represents existing, independent WMT call 73
}

int main(void)
{
    struct fxfg_dxmt_provenance proof = {31, 7, 89, 101};
    struct fxfg_wine_pair_request req = fxfg_wine_pair_make(FXFG_WINE_PAIR_HELLO, NULL);
    CHECK(fxfg_wine_pair_request_valid(&req));
    ++req.abi;
    CHECK(!fxfg_wine_pair_request_valid(&req));
    CHECK(!fxfg_wine_pair_send(incompatible, FXFG_WINE_PAIR_HELLO, NULL));
    CHECK(!fxfg_wine_pair_send(NULL, 72, &proof));
    CHECK(fxfg_wine_pair_send(matched, FXFG_WINE_PAIR_HELLO, NULL));
    CHECK(fxfg_wine_pair_send(matched, 72, &proof));
    CHECK(fxfg_wine_pair_send(matched, 73, &proof));
    CHECK(checked == 3);
    CHECK(!fxfg_wine_pair_send(matched, 74, &proof));
    struct fxfg_dxmt_provenance saved = {0};
    CHECK(create_stock_then_observe(NULL, &saved) == 89);
    observe_then_release_stock(NULL, &saved);
    CHECK(create_stock_then_observe(incompatible, &saved) == 89);
    observe_then_release_stock(incompatible, &saved);
    CHECK(!saved.xid && stock_create_calls == 2 && stock_release_calls == 2);
#ifdef _WIN32
    /* This test build uses an absent approved root. Real Win32 loader fallback
     * is linked, but a game, Wine instance or installed path is not required. */
    SetLastError(7);
    CHECK(!fxfg_dev_dxmt_event(72, &proof) && GetLastError() == 7);
#endif
    puts("missing|mismatched=stock-create-and-release-preserved; matched=HELLO/72/73");
    return 0;
}
