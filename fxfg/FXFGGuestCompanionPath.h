#ifndef FXFG_GUEST_COMPANION_PATH_H
#define FXFG_GUEST_COMPANION_PATH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct the path from an already verified DOS drive mapping and the
 * same UID/session token as the Guest broker. No arbitrary root or filename
 * is accepted. This does not establish the DOS drive mapping, hash a binary,
 * or authorize a load; the caller must still do those checks. */
/* The only possible mount boundary precedes these two fixed suffixes.
 * No other parent, companion directory or file can be a reparse point. */
static inline bool fxfg_guest_mount_index(size_t end, size_t length)
{
    return end < length && (length - end == sizeof("\\companion\\fxfg_window_v1.dll") - 1
                         || length - end == sizeof("\\companion\\fxfg_window_v1.so") - 1);
}

enum fxfg_guest_role {
    FXFG_GUEST_PE,
    FXFG_GUEST_UNIX,
};

static inline bool
fxfg_companion_path(uint16_t drive, uint32_t uid, const uint16_t *token,
                   enum fxfg_guest_role role, uint16_t *result, size_t capacity)
{
    if (!result || !capacity) return false;
    result[0] = 0;
    if (!token || drive < 'A' || drive > 'Z' || !uid ||
        (role != FXFG_GUEST_PE && role != FXFG_GUEST_UNIX)) return false;

    /* These local copies let us reject truncated/overlong inputs without
     * handing a partly formed path to a platform loader. */
    uint16_t safe_token[32];
    for (size_t i = 0; i < 32; ++i) {
        const uint16_t ch = token[i];
        if (!((ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'f'))) return false;
        safe_token[i] = ch;
    }
    if (token[32]) return false;

    uint16_t digits[10];
    size_t length = 0;
    do {
        digits[length++] = (uint16_t)('0' + uid % 10);
        uid /= 10;
    } while (uid != 0);

    const char prefix[] = ":\\run\\user\\";
    const char session[] = "\\fxfg-window-v1.";
    const char basename[] = "\\companion\\fxfg_window_v1.";
    const char *extension = role == FXFG_GUEST_PE ? "dll" : "so";
    const size_t needed = 1 + sizeof(prefix) - 1 + length + sizeof(session) - 1 +
        sizeof(safe_token) / sizeof(safe_token[0]) + sizeof(basename) - 1 +
        (role == FXFG_GUEST_PE ? 3 : 2) + 1;
    if (capacity < needed) return false;
    size_t pos = 0;
    result[pos++] = drive;
    for (size_t i = 0; prefix[i]; ++i) result[pos++] = (uint16_t)prefix[i];
    while (length) result[pos++] = digits[--length];
    for (size_t i = 0; session[i]; ++i) result[pos++] = (uint16_t)session[i];
    for (size_t i = 0; i < 32; ++i) result[pos++] = safe_token[i];
    for (size_t i = 0; basename[i]; ++i) result[pos++] = (uint16_t)basename[i];
    for (size_t i = 0; extension[i]; ++i) result[pos++] = (uint16_t)extension[i];
    result[pos] = 0;
    return true;
}

#endif
