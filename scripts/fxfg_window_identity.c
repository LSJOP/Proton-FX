/* Read-only Wine/X11 window identity witness. No process handles or hooks.
 * Not deployed or run by FXFG. Requires the already-selected Wine server. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct query {
    uintptr_t xid;
    HWND hwnd;
    DWORD owner;
    unsigned matches;
};

static WCHAR property[] = L"__wine_x11_whole_window";

static BOOL CALLBACK scan_window(HWND window, LPARAM parameter) {
    struct query *query = (struct query *)parameter;
    if (!IsWindowVisible(window) || (uintptr_t)GetPropW(window, property) != query->xid)
        return TRUE;
    DWORD pid = 0;
    if (!GetWindowThreadProcessId(window, &pid) || !pid)
        return TRUE;
    query->matches++;
    if (query->matches == 1) {
        query->hwnd = window;
        query->owner = pid;
    }
    return TRUE;
}

int main(int argc, char **argv) {
    if (argc != 2 || argv[1][0] < '0' || argv[1][0] > '9')
        return 2;
    char *end = NULL;
    errno = 0;
    const unsigned long long xid = strtoull(argv[1], &end, 0);
    if (errno || !end || *end || !xid || xid > UINT32_MAX)
        return 2;
    struct query query = { .xid = (uintptr_t)xid };
    if (!EnumWindows(scan_window, (LPARAM)&query) || query.matches != 1)
        return 3;
    DWORD pid = 0;
    if (!IsWindow(query.hwnd) || !IsWindowVisible(query.hwnd) ||
        !GetWindowThreadProcessId(query.hwnd, &pid) || pid != query.owner ||
        (uintptr_t)GetPropW(query.hwnd, property) != query.xid ||
        (uintptr_t)query.hwnd > UINT32_MAX)
        return 4;
    printf("{\"schema\":1,\"xid\":%lu,\"hwnd\":%lu,\"windows_pid\":%lu}\n",
           (unsigned long)query.xid, (unsigned long)(uintptr_t)query.hwnd, (unsigned long)pid);
    return 0;
}
