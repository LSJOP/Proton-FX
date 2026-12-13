#include "../fxfg/FXFGGuestCompanionPath.h"
#include <assert.h>
#include <string.h>

static void ascii(const uint16_t *wide, char *narrow)
{
    while (*wide) {
        assert(*wide <= 0x7f);
        *narrow++ = (char)*wide++;
    }
    *narrow = 0;
}

static void token16(const char *input, uint16_t *out)
{
    while (*input) *out++ = (uint16_t)*input++;
    *out = 0;
}

int main(void)
{
    const char *token = "0123456789abcdef0123456789abcdef";
    const char *expected = "G:\\run\\user\\1000\\fxfg-window-v1.0123456789abcdef0123456789abcdef\\companion\\fxfg_window_v1.dll";
    uint16_t wide[100], info[40];
    char rendered[100];
    token16(token, info);
    assert(fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, strlen(expected) + 1));
    ascii(wide, rendered);
    assert(strcmp(rendered, expected) == 0);
    for (size_t i = 0; i <= strlen(rendered); ++i)
        if (rendered[i] == 0 || rendered[i] == 92)
            assert(fxfg_guest_mount_index(i, strlen(rendered)) == (rendered + i == strstr(rendered, "\\companion")));
    assert(!fxfg_guest_mount_index(SIZE_MAX, 0));
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, strlen(expected)));
    assert(wide[0] == 0);
    assert(fxfg_companion_path('H', UINT32_MAX, info, FXFG_GUEST_UNIX, wide, 100));
    ascii(wide, rendered);
    assert(strcmp(rendered, "H:\\run\\user\\4294967295\\fxfg-window-v1.0123456789abcdef0123456789abcdef\\companion\\fxfg_window_v1.so") == 0);
    assert(!fxfg_companion_path('g', 1000, info, FXFG_GUEST_PE, wide, 100));
    assert(!fxfg_companion_path(0, 1000, info, FXFG_GUEST_PE, wide, 100));
    assert(!fxfg_companion_path('G', 0, info, FXFG_GUEST_PE, wide, 100));
    assert(!fxfg_companion_path('G', 1000, info, (enum fxfg_guest_role)77, wide, 100));
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, 0));
    token16("abc", info);
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, 100));
    token16("0123456789abcdef0123456789abcdef0", info);
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, 100));
    token16("0123456789abcdef0123456789abcdeF", info);
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, 100));
    token16(token, info);
    info[28] = '\\';
    assert(!fxfg_companion_path('G', 1000, info, FXFG_GUEST_PE, wide, 100));
    return 0;
}
