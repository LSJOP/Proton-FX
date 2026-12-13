#ifndef FXFG_DEV_DXMT_COMPANION_H
#define FXFG_DEV_DXMT_COMPANION_H

#include "FXFGDevWinePair.h"

#ifdef _WIN32
#if defined(FXFG_GUEST_WINDOW_SESSION)
#include "FXFGGuestCompanionPath.h"
/* Wine d360cd46 reports a device boundary as a mount-point reparse tag.
 * Only the generated session directory is shared into the Steam runtime.
 * Check the name without following links and independently query its handle. */
static inline bool fxfg_guest_mount(const WCHAR *path, DWORD end, DWORD length)
{
    if (!fxfg_guest_mount_index(end, length)) return false;
    WIN32_FIND_DATAW entry;
    HANDLE search = FindFirstFileW(path, &entry);
    if (search == INVALID_HANDLE_VALUE) return false;
    FindClose(search);
    if (entry.dwReserved0 != IO_REPARSE_TAG_MOUNT_POINT
        || !(entry.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) return false;
    HANDLE dir = CreateFileW(path, FILE_READ_ATTRIBUTES,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
        FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (dir == INVALID_HANDLE_VALUE) return false;
    FILE_ATTRIBUTE_TAG_INFO tag;
    const bool valid = GetFileInformationByHandleEx(dir, FileAttributeTagInfo, &tag, sizeof tag)
        && (tag.FileAttributes & FILE_ATTRIBUTE_DIRECTORY)
        && (tag.FileAttributes & FILE_ATTRIBUTE_REPARSE_POINT)
        && tag.ReparseTag == IO_REPARSE_TAG_MOUNT_POINT;
    CloseHandle(dir);
    return valid;
}
#endif

/* Called only with the canonical generated PE/Unix paths or fixed DEV paths. */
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
        if (attr == INVALID_FILE_ATTRIBUTES || (!!save != !!(attr & FILE_ATTRIBUTE_DIRECTORY)))
            return false;
        if (attr & FILE_ATTRIBUTE_REPARSE_POINT) {
#if defined(FXFG_GUEST_WINDOW_SESSION)
            if (!save || !fxfg_guest_mount(full, i, n)) return false;
#else
            return false;
#endif
        }
        full[i] = save;
    }
    return true;
}

#if defined(FXFG_GUEST_WINDOW_SESSION)
#if defined(FXFG_DEV_DXMT_COMPONENT_ROOT)
#error Choose exactly one companion scope.
#endif
/* These are launch-scoped path inputs, not admission. The launch adapter must
 * verify the live DOS mapping and signed bytes; the Guest receiver must verify
 * the mapped files and process independently before Host window admission. */
static inline bool fxfg_guest_windows_component(enum fxfg_guest_role role, WCHAR out[MAX_PATH])
{
    WCHAR drive[2], uid[11], session[33];
    if (GetEnvironmentVariableW(L"FXFG_WINDOW_DOS_DRIVE_V1", drive, 2) != 1
        || GetEnvironmentVariableW(L"FXFG_WINDOW_SESSION_V1", session, 33) != 32) return false;
    const DWORD n = GetEnvironmentVariableW(L"FXFG_WINDOW_UID_V1", uid, 11);
    if (n < 1 || n > 10 || uid[0] < '1' || uid[0] > '9') return false;
    uint32_t parsed = 0;
    for (DWORD i = 0; i < n; ++i) {
        if (uid[i] < '0' || uid[i] > '9') return false;
        const uint32_t digit = uid[i] - '0';
        if (parsed > (UINT32_MAX - digit) / 10) return false;
        parsed = parsed * 10 + digit;
    }
    uint16_t raw[MAX_PATH], token[33];
    for (DWORD i = 0; i < 33; ++i) token[i] = session[i];
    if (!fxfg_companion_path(drive[0], parsed, token, role, raw, MAX_PATH)) return false;
    for (DWORD i = 0; i < MAX_PATH; ++i) {
        out[i] = raw[i];
        if (!raw[i]) return true;
    }
    return false;
}
#endif

#if defined(FXFG_GUEST_WINDOW_SESSION) && defined(FXFG_DEV_DXMT_PROVENANCE)
/* Fixed categories in the existing Wine debug stream, no session material. */
static inline void fxfg_guest_refusal(unsigned phase)
{
    const DWORD saved = GetLastError();
    char message[] = "FXFG window refusal 0";
    message[sizeof message - 2] = (char)('0' + phase);
    OutputDebugStringA(message);
    SetLastError(saved);
}
#endif

static inline bool fxfg_dev_dxmt_event(unsigned call, const struct fxfg_dxmt_provenance *proof)
{
#if defined(FXFG_DEV_DXMT_COMPONENT_ROOT) || defined(FXFG_GUEST_WINDOW_SESSION)
    if ((call != 72 && call != 73) || !proof || !proof->xid) return false;
    typedef BOOL (WINAPI *event_fn)(unsigned, const struct fxfg_dxmt_provenance *);
    static event_fn event;
    static LONG state;
    const DWORD error = GetLastError();
    LONG selected = InterlockedCompareExchange(&state, 1, 0);
    if (selected == 0) {
#if defined(FXFG_GUEST_WINDOW_SESSION)
        WCHAR path[MAX_PATH];
        const bool scoped = fxfg_guest_windows_component(FXFG_GUEST_PE, path);
#else
        static const WCHAR path[] = FXFG_DEV_DXMT_COMPONENT_ROOT L"\\fxfg_devlayer_v1.dll";
        const bool scoped = true;
#endif
        if (scoped && fxfg_dev_approved_path(path)) {
            HMODULE dll = LoadLibraryExW(path, NULL, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
#if defined(FXFG_GUEST_WINDOW_SESSION) && defined(FXFG_DEV_DXMT_PROVENANCE)
            if (!dll) {
                const DWORD failure = GetLastError();
                fxfg_guest_refusal(failure == ERROR_MOD_NOT_FOUND ? 1 :
                    failure == ERROR_ACCESS_DENIED ? 2 : failure == ERROR_BAD_EXE_FORMAT ? 3 : 4);
            }
#endif
            if (dll) {
                WCHAR loaded[MAX_PATH];
                const DWORD count = GetModuleFileNameW(dll, loaded, MAX_PATH);
                if (count > 0 && count < MAX_PATH && !lstrcmpW(loaded, path))
                    event = (event_fn)(uintptr_t)GetProcAddress(dll, FXFG_WINE_PAIR_EXPORT);
#if defined(FXFG_GUEST_WINDOW_SESSION) && defined(FXFG_DEV_DXMT_PROVENANCE)
                if (!event) fxfg_guest_refusal(5);
#endif
                if (!event) FreeLibrary(dll);
            }
        }
#if defined(FXFG_GUEST_WINDOW_SESSION) && defined(FXFG_DEV_DXMT_PROVENANCE)
        else fxfg_guest_refusal(scoped ? 8 : 9);
#endif
        selected = event ? 2 : -1;
        InterlockedExchange(&state, selected);
    }
    const bool success = selected == 2 && event(call, proof);
    if (selected == 2 && !success) {
        InterlockedExchange(&state, -1);
#if defined(FXFG_GUEST_WINDOW_SESSION) && defined(FXFG_DEV_DXMT_PROVENANCE)
        fxfg_guest_refusal(6);
#endif
    }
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
