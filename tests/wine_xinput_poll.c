/* Time XInput polling when no controller is attached. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <xinput.h>
#include <stdio.h>

int main(void)
{
    const unsigned int calls = 12000;
    XINPUT_STATE state;
    LARGE_INTEGER start, end, frequency;

    XInputGetState(0, &state);
    Sleep(350);
    QueryPerformanceFrequency(&frequency);
    for (unsigned int rep = 0; rep < 5; ++rep)
    {
        unsigned int disconnected = 0;
        QueryPerformanceCounter(&start);
        for (unsigned int i = 0; i < calls; ++i)
        {
            DWORD result = XInputGetState(i & 3, &state);
            if (result == ERROR_DEVICE_NOT_CONNECTED) ++disconnected;
            else
            {
                fprintf(stderr, "Unexpected XInput status %lu for slot %u\n", result, i & 3);
                return 1;
            }
        }
        QueryPerformanceCounter(&end);
        printf("%u,%u,%llu\n", rep, disconnected,
               (end.QuadPart - start.QuadPart) * 1000000ull / frequency.QuadPart);
    }
    return 0;
}
