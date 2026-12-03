/* Probe timed Wine waits through the Windows ntdll interface. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

typedef LONG (WINAPI *delay_fn)(BOOLEAN, const LARGE_INTEGER *);

static unsigned int apc_calls;

static void CALLBACK on_apc(ULONG_PTR value)
{
    apc_calls += (unsigned int)value;
}

static void require(int condition, const char *message)
{
    if (!condition)
    {
        fprintf(stderr, "%s\n", message);
        exit(1);
    }
}

static void mark(const char *message, DWORD length)
{
    DWORD written;
    require(WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), message, length, &written, NULL)
            && written == length, "could not write syscall trace marker");
}

int main(void)
{
    delay_fn delay = (void *)GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "NtDelayExecution");
    LARGE_INTEGER start, end, frequency, timeout;
    FILETIME system_time;
    ULARGE_INTEGER current;
    LONG status;

    require(delay != NULL && QueryPerformanceFrequency(&frequency), "missing timing functions");
    timeout.QuadPart = 0;
    status = delay(FALSE, &timeout);
    require(status == 0 || status == 0x40000024, "unexpected status for zero timeout");

    timeout.QuadPart = -300000;
    require(QueueUserAPC(on_apc, GetCurrentThread(), 1), "could not queue APC");
    QueryPerformanceCounter(&start);
    mark("PROTONFX_RELATIVE_BEGIN\n", sizeof("PROTONFX_RELATIVE_BEGIN\n") - 1);
    status = delay(FALSE, &timeout);
    mark("PROTONFX_RELATIVE_END\n", sizeof("PROTONFX_RELATIVE_END\n") - 1);
    QueryPerformanceCounter(&end);
    require(status == 0, "non-alertable relative delay failed");
    require(end.QuadPart - start.QuadPart >= frequency.QuadPart * 29 / 1000,
            "non-alertable relative delay returned early");
    require(!apc_calls, "non-alertable delay dispatched the APC");
    require(delay(TRUE, &timeout) == 0xc0 && apc_calls == 1, "alertable delay did not dispatch APC");

    GetSystemTimePreciseAsFileTime(&system_time);
    current.LowPart = system_time.dwLowDateTime;
    current.HighPart = system_time.dwHighDateTime;
    timeout.QuadPart = current.QuadPart + 300000;
    require(delay(FALSE, &timeout) == 0, "absolute delay failed");
    GetSystemTimePreciseAsFileTime(&system_time);
    current.LowPart = system_time.dwLowDateTime;
    current.HighPart = system_time.dwHighDateTime;
    require(current.QuadPart >= (ULONGLONG)timeout.QuadPart, "absolute delay returned early");

    timeout.QuadPart = 1;
    require(delay(FALSE, &timeout) == 0, "expired absolute delay failed");
    puts("Zero, relative, absolute, expired and APC wait checks passed");
    return 0;
}
