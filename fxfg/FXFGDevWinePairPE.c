/* Separately built versioned native DEV PE. Deliberately NOT winebuild
 * --builtin: Wine's builtin basename lookup could escape the approved root. */
#include "FXFGDevDXMTCompanion.h"
#include <winternl.h>

#if !defined(__x86_64__) || defined(__arm64ec__)
#error Only the pinned x86-64 DEV Wine self-process dispatcher is supported.
#endif

#if !defined(FXFG_DEV_DXMT_COMPONENT_ROOT) && !defined(FXFG_GUEST_WINDOW_SESSION)
#error The separately verified DEV tool must supply the exact component root.
#endif

_Static_assert(sizeof(struct fxfg_wine_pair_request) == 56, "DEV paired record ABI");

typedef NTSTATUS (WINAPI *dispatch_fn)(uint64_t, unsigned int, void *);
typedef NTSTATUS (WINAPI *query_fn)(HANDLE, const void *, ULONG, void *, SIZE_T, SIZE_T *);
static dispatch_fn dispatcher;
static uint64_t unix_handle;

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID unused)
{
    (void)unused;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}

static bool find_exact_unix_peer(void)
{
#if defined(FXFG_GUEST_WINDOW_SESSION)
    WCHAR dos[MAX_PATH], absolute[MAX_PATH + 4] = L"\\??\\";
    if (!fxfg_guest_windows_component(FXFG_GUEST_UNIX, dos)) return false;
    unsigned count = 0;
    while (count < MAX_PATH && dos[count]) {
        absolute[4 + count] = dos[count];
        ++count;
    }
    if (count == MAX_PATH) return false;
    absolute[4 + count] = 0;
    const USHORT length = (USHORT)((count + 4) * sizeof(WCHAR));
#else
    static const WCHAR dos[] = FXFG_DEV_DXMT_COMPONENT_ROOT L"\\fxfg_devlayer_v1.so";
    static const WCHAR absolute[] = L"\\??\\" FXFG_DEV_DXMT_COMPONENT_ROOT L"\\fxfg_devlayer_v1.so";
    const USHORT length = sizeof absolute - sizeof(WCHAR);
#endif
    HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    if (!ntdll || !fxfg_dev_approved_path(dos)) return false;
    const dispatch_fn *wine_entry = (const dispatch_fn *)(uintptr_t)GetProcAddress(
        ntdll, "__wine_unix_call_dispatcher");
    const query_fn query = (query_fn)(uintptr_t)GetProcAddress(ntdll, "NtQueryVirtualMemory");
    if (!wine_entry || !*wine_entry || !query) return false;

    // This is the pinned Wine d360cd46 winecrt0's __wine_load_unix_lib
    // operation. Its helper is not shipped by the cached DXMT winecrt0.
    // ntdll resolves the explicit NT path (not its dll_paths search list).
    enum { WineLoadUnixLibByName = 1002 };
    UNICODE_STRING name = {length, (USHORT)(length + sizeof(WCHAR)), (WCHAR *)absolute};
    uint64_t response[2] = {0};
    if (query(GetCurrentProcess(), &name, WineLoadUnixLibByName, response, sizeof response, NULL)
        || !response[0] || !response[1]) return false;
    dispatcher = *wine_entry;
    unix_handle = response[1];
    return true;
}

static uint32_t send_request(struct fxfg_wine_pair_request *r)
{
    return (uint32_t)dispatcher(unix_handle, 0, r);
}

__declspec(dllexport) BOOL WINAPI
fxfg_dev_dxmt_event_v1(unsigned call, const struct fxfg_dxmt_provenance *probe)
{
    if ((call != 72 && call != 73) || !probe) return FALSE;
    static LONG state; /* 0 uninitialized, 1 busy, 2 ready, -1 permanently unavailable */
    const DWORD saved = GetLastError();
    LONG selected = InterlockedCompareExchange(&state, 1, 0);
    if (!selected) {
        selected = find_exact_unix_peer()
            && fxfg_wine_pair_send(send_request, FXFG_WINE_PAIR_HELLO, NULL) ? 2 : -1;
        InterlockedExchange(&state, selected);
    }
    BOOL sent = selected == 2 && fxfg_wine_pair_send(send_request, call, probe);
    if (selected == 2 && !sent) InterlockedExchange(&state, -1);
    SetLastError(saved);
    return sent;
}
