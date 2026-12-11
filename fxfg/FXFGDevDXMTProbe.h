#ifndef FXFG_DEV_DXMT_PROBE_H
#define FXFG_DEV_DXMT_PROBE_H

#include <stdbool.h>
#include <stdint.h>

enum fxfg_dxmt_category {
    FXFG_DXMT_ABSENT,
    FXFG_DXMT_NOT_OWNED,
    FXFG_DXMT_CHANGED,
    FXFG_DXMT_CREATE_FAILED,
    FXFG_DXMT_EXACT,
};

struct fxfg_dxmt_window {
    uint32_t owner;
    uint32_t thread;
    uint32_t xid;
};

/* These are private in-process diagnostics, never write these wire handles
 * as status/logs. The trusted owner derives the same opaque tag as Host. */
struct fxfg_dxmt_provenance {
    uint32_t xid;
    uint64_t hwnd, view, layer;
};

static inline void fxfg_dxmt_clear(struct fxfg_dxmt_provenance *probe)
{
    probe->xid = 0;
    probe->hwnd = probe->view = probe->layer = 0;
}

static inline enum fxfg_dxmt_category
fxfg_dxmt_capture_create(struct fxfg_dxmt_provenance *probe, uint32_t self,
                         struct fxfg_dxmt_window before, struct fxfg_dxmt_window after,
                         uint64_t hwnd, uint64_t view, uint64_t layer)
{
    const bool was_live = probe->xid != 0;
    fxfg_dxmt_clear(probe);
    if (!hwnd || hwnd > UINT32_MAX || !view || !layer)
        return FXFG_DXMT_CREATE_FAILED;
    if (!self || !before.owner || !after.owner || !before.thread || !after.thread)
        return FXFG_DXMT_ABSENT;
    if (before.owner != self || after.owner != self)
        return FXFG_DXMT_NOT_OWNED;
    if (!before.xid || !after.xid)
        return FXFG_DXMT_ABSENT;
    if (was_live || before.thread != after.thread || before.xid != after.xid)
        return FXFG_DXMT_CHANGED;
    probe->xid = before.xid;
    probe->hwnd = hwnd;
    probe->view = view;
    probe->layer = layer;
    return FXFG_DXMT_EXACT;
}

/* Call before ReleaseMetalView; property teardown must not suppress a retire. */
static inline bool
fxfg_dxmt_capture_release(struct fxfg_dxmt_provenance *probe)
{
    const bool was_live = probe->xid != 0;
    fxfg_dxmt_clear(probe);
    return was_live;
}

#ifdef _WIN32
#include <windows.h>

/* Name and lifetime are pinned to Wine winex11.drv/window.c. Read only the
 * exact swapchain HWND in this process; do not enumerate or open a process.
 * Preserve the caller's Win32 last-error value across diagnostic calls. */
static inline struct fxfg_dxmt_window
fxfg_dxmt_sample_own_window(uintptr_t handle)
{
    const DWORD saved_error = GetLastError();
    const HWND hwnd = (HWND)handle;
    const DWORD self = GetCurrentProcessId();
    DWORD owner = 0, owner_after = 0;
    const DWORD thread = GetWindowThreadProcessId(hwnd, &owner);
    struct fxfg_dxmt_window result = {owner, thread, 0};
    if (thread && owner == self) {
        const uintptr_t xid = (uintptr_t)GetPropW(hwnd, L"__wine_x11_whole_window");
        const DWORD thread_after = GetWindowThreadProcessId(hwnd, &owner_after);
        if (thread_after == thread && owner_after == owner && xid <= UINT32_MAX)
            result.xid = (uint32_t)xid;
    }
    SetLastError(saved_error);
    return result;
}
#endif

#endif
