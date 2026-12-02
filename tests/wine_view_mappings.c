/* Check file-backed view lookups, reuse and churn through the public Wine client APIs. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <psapi.h>

typedef unsigned long long size;
typedef LARGE_INTEGER ticks;
#define VIEW_SIZE 65536
#define MAX_VIEWS 20000

static unsigned char *views[MAX_VIEWS];
static char output[240];
static unsigned int used;

static void append(const char *text)
{
    while (*text) output[used++] = *text++;
}

static void number(size value)
{
    char digits[24];
    unsigned int len = 0;
    do {
        digits[len++] = '0' + value % 10;
        value /= 10;
    } while (value);
    while (len) output[used++] = digits[--len];
}

static void line(void)
{
    DWORD written;
    append("\r\n");
    WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), output, used, &written, 0);
    used = 0;
}

static void check(int good, const char *stage)
{
    if (good) return;
    append(stage);
    line();
    ExitProcess(1);
}

static int file_at_offset(HANDLE process, unsigned char *view)
{
    static const WCHAR suffix[] = L"\\view-data.bin";
    WCHAR path[MAX_PATH];
    const DWORD length = GetMappedFileNameW(process, view + VIEW_SIZE - 1, path, MAX_PATH);
    const size_t suffix_length = ARRAYSIZE(suffix) - 1;
    return length >= suffix_length && length < MAX_PATH &&
           !lstrcmpiW(path + length - suffix_length, suffix);
}

static void run(HANDLE mapping, unsigned int count)
{
    enum { operations = 1000 };
    ticks start, inserted, lookup_start, queried, churned, deleted;
    unsigned int seed = 17;
    QueryPerformanceCounter(&start);

    for (unsigned int i = 0; i < count; ++i)
    {
        views[i] = MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, VIEW_SIZE);
        check(views[i] && *views[i] == 'P', "map or content");
    }
    QueryPerformanceCounter(&inserted);
    if (count == MAX_VIEWS)
    {
        append("PEAK");
        line();
        Sleep(1600);
    }
    QueryPerformanceCounter(&lookup_start);

    for (unsigned int i = 0; i < operations; ++i)
    {
        seed = seed * 1664525u + 1013904223u;
        check(file_at_offset(GetCurrentProcess(), views[seed % count]), "interior lookup");
    }
    QueryPerformanceCounter(&queried);

    for (unsigned int i = 0; i < operations; ++i)
    {
        unsigned int slot = seed % count;
        seed = seed * 1664525u + 1013904223u;
        check(UnmapViewOfFile(views[slot]), "remove");
        check(!file_at_offset(GetCurrentProcess(), views[slot]), "lookup after remove");
        views[slot] = MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, VIEW_SIZE);
        check(views[slot] && *views[slot] == 'P', "reinsert or content");
    }
    QueryPerformanceCounter(&churned);

    for (unsigned int i = count; i != 0; --i)
        check(UnmapViewOfFile(views[i - 1]), "final remove");
    QueryPerformanceCounter(&deleted);

    number(count);
    append(","); number(inserted.QuadPart - start.QuadPart);
    append(","); number(queried.QuadPart - lookup_start.QuadPart);
    append(","); number(churned.QuadPart - queried.QuadPart);
    append(","); number(deleted.QuadPart - churned.QuadPart);
    line();
    if (count == MAX_VIEWS)
    {
        append("END");
        line();
        Sleep(500);
    }
}

int main(void)
{
    HANDLE file = CreateFileA("view-data.bin", GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    check(file != INVALID_HANDLE_VALUE, "open");
    HANDLE mapping = CreateFileMappingA(file, NULL, PAGE_READONLY, 0, 0, NULL);
    check(mapping != 0, "section");
    append("views,insert_ticks,1000_interior_lookup_ticks,1000_churn_ticks,delete_ticks");
    line();
    run(mapping, 256);
    run(mapping, 8192);
    run(mapping, MAX_VIEWS);
    check(CloseHandle(mapping) && CloseHandle(file), "close");
    return 0;
}
