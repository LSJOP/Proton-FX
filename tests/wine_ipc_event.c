#include <windows.h>

int main(void)
{
    for (unsigned int i = 0; i < 64; ++i)
    {
        HANDLE event = CreateEventW(NULL, TRUE, FALSE, NULL);
        if (!event || !SetEvent(event) || WaitForSingleObject(event, 0) != WAIT_OBJECT_0 ||
            !ResetEvent(event) || WaitForSingleObject(event, 0) != WAIT_TIMEOUT ||
            !CloseHandle(event))
            return 1;
    }
    return 0;
}
