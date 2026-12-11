/* Isolated probe fixture: never loads a game, Wine server, or WMTR. */
#include "FXFGDevDXMTProbe.h"

#include <stdio.h>
#include <stdlib.h>

#define CHECK(test) do { if (!(test)) { fprintf(stderr, "line %d: %s\n", __LINE__, #test); return EXIT_FAILURE; } } while (0)

int main(void)
{
    struct fxfg_dxmt_provenance probe = {0};
    const struct fxfg_dxmt_window own = {13, 19, 31};
    const struct fxfg_dxmt_window moved = {13, 19, 61};
    const struct fxfg_dxmt_window respawned = {13, 39, 31};
    const struct fxfg_dxmt_window foreign = {17, 19, 31};
    const struct fxfg_dxmt_window absent = {13, 19, 0};

    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, own, 7, 89, 101) == FXFG_DXMT_EXACT);
    CHECK(probe.xid == own.xid && probe.hwnd == 7 && probe.view == 89 && probe.layer == 101);
    CHECK(fxfg_dxmt_capture_release(&probe) && !probe.xid && !probe.hwnd && !probe.view && !probe.layer);
    CHECK(!fxfg_dxmt_capture_release(&probe));
    puts("own-stable-create=exact, release=retired");

    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, moved, 7, 89, 101) == FXFG_DXMT_CHANGED);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, respawned, 7, 89, 101) == FXFG_DXMT_CHANGED);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, foreign, 7, 89, 101) == FXFG_DXMT_NOT_OWNED);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, foreign, own, 7, 89, 101) == FXFG_DXMT_NOT_OWNED);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, absent, 7, 89, 101) == FXFG_DXMT_ABSENT);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, own, 7, 0, 101) == FXFG_DXMT_CREATE_FAILED);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, own, 7, 89, 0) == FXFG_DXMT_CREATE_FAILED);
    CHECK(!probe.xid && !probe.hwnd && !probe.view && !probe.layer);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, own, 7, 89, 101) == FXFG_DXMT_EXACT);
    CHECK(fxfg_dxmt_capture_create(&probe, 13, own, own, 7, 89, 101) == FXFG_DXMT_CHANGED);
    CHECK(!probe.xid && !probe.hwnd && !probe.view && !probe.layer);
    puts("foreign|absent|changed|duplicate|failed-create=refused");

#ifdef _WIN32
    /* This window belongs only to the fixture. No synthetic Wine property is
     * installed; a native Windows run must show unavailable, not invent one. */
    const HWND window = CreateWindowExW(0, L"STATIC", L"FXFG local fixture", WS_POPUP,
                                        0, 0, 16, 16, NULL, NULL, NULL, NULL);
    CHECK(window != NULL);
    SetLastError(0x4142);
    const struct fxfg_dxmt_window live = fxfg_dxmt_sample_own_window((uintptr_t)window);
    CHECK(GetLastError() == 0x4142 && live.owner == GetCurrentProcessId() && live.thread != 0);
    puts(live.xid ? "fixture-window=property-observed" : "fixture-window=no-wine-xid");
    CHECK(DestroyWindow(window));
    CHECK(!fxfg_dxmt_sample_own_window((uintptr_t)window).xid);
#endif
    return EXIT_SUCCESS;
}
