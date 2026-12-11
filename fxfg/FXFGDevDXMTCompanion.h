#ifndef FXFG_DEV_DXMT_COMPANION_H
#define FXFG_DEV_DXMT_COMPANION_H

#include "FXFGDevWinePair.h"

#ifdef _WIN32
/* Require an absolute, canonical, non-reparse path. The signed DEV recipe
 * verifies the regular files and compiles its approved component root as a
 * literal for both modules. No environment/registry/current-directory lookup. */
static inline bool fxfg_dev_approved_path(const WCHAR *path)
{
    if (!(((path[0] >= 'A' && path[0] <= 'Z') || (path[0] >= 'a' && path[0] <= 'z'))
          && path[1] == ':' && path[2] == '\\')) return false;
    WCHAR full[MAX_PATH];
    const DWORD n = GetFullPathNameW(path, MAX_PATH, full, NULL);
    if (n <= 3 || n >= MAX_PATH || lstrcmpW(full, path)) return false;
    for (DWORD i = 3; i <= n; ++i) {
        if (full[i] != '\\' && full[i] != 0) continue;
        const WCHAR save = full[i];
        full[i] = 0;
        const DWORD attr = GetFileAttributesW(full);
        full[i] = save;
        if (attr == INVALID_FILE_ATTRIBUTES || (attr & FILE_ATTRIBUTE_REPARSE_POINT)
            || (!!save != !!(attr & FILE_ATTRIBUTE_DIRECTORY))) return false;
    }
    return true;
}

static inline bool fxfg_dev_dxmt_event(unsigned call, const struct fxfg_dxmt_provenance *proof)
{
#if defined(FXFG_DEV_DXMT_COMPONENT_ROOT)
    if ((call != 72 && call != 73) || !proof || !proof->xid) return false;
    static const WCHAR path[] = FXFG_DEV_DXMT_COMPONENT_ROOT L"\\fxfg_devlayer_v1.dll";
    typedef BOOL (WINAPI *event_fn)(unsigned, const struct fxfg_dxmt_provenance *);
    static event_fn event;
    static LONG state;
    const DWORD error = GetLastError();
    LONG selected = InterlockedCompareExchange(&state, 1, 0);
    if (selected == 0) {
        if (fxfg_dev_approved_path(path)) {
            HMODULE dll = LoadLibraryExW(path, NULL, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
            if (dll) {
                WCHAR loaded[MAX_PATH];
                const DWORD count = GetModuleFileNameW(dll, loaded, MAX_PATH);
                if (count > 0 && count < MAX_PATH && !lstrcmpW(loaded, path))
                    event = (event_fn)(uintptr_t)GetProcAddress(dll, FXFG_WINE_PAIR_EXPORT);
                if (!event) FreeLibrary(dll);
            }
        }
        selected = event ? 2 : -1;
        InterlockedExchange(&state, selected);
    }
    const bool success = selected == 2 && event(call, proof);
    if (selected == 2 && !success) InterlockedExchange(&state, -1);
    SetLastError(error);
    return success;
#else
    (void)call;
    (void)proof;
    return false;
#endif
}
#endif

#endif
