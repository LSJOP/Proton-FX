#ifndef FXFG_DEV_LAYER_TAG_H
#define FXFG_DEV_LAYER_TAG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <CommonCrypto/CommonHMAC.h>

enum { FXFG_DEV_TAG_BYTES = 32, FXFG_DEV_TAG_HEX = 64, FXFG_DEV_TAG_MAX = 64 };

typedef struct {
    uint64_t seen[FXFG_DEV_TAG_MAX];
    size_t used;
    bool invalid;
} FXFGDevLayerTags;

static inline int fxfg_dev_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

static inline bool fxfg_dev_layer_key(const char *hex, uint8_t key[FXFG_DEV_TAG_BYTES]) {
    if (!hex || strnlen(hex, FXFG_DEV_TAG_HEX + 1) != FXFG_DEV_TAG_HEX) return false;
    uint8_t any = 0;
    for (size_t i = 0; i < FXFG_DEV_TAG_BYTES; ++i) {
        int high = fxfg_dev_nibble(hex[2 * i]), low = fxfg_dev_nibble(hex[2 * i + 1]);
        if (high < 0 || low < 0) return false;
        any |= key[i] = (uint8_t)((high << 4) | low);
    }
    return any != 0;
}

static inline bool fxfg_dev_layer_tag(FXFGDevLayerTags *tags, const uint8_t key[FXFG_DEV_TAG_BYTES],
                                     uint64_t hwnd, uint64_t view, uint64_t layer,
                                     uint8_t out[FXFG_DEV_TAG_BYTES]) {
    if (tags->invalid) return false;
    // When Metal reuses any layer address, stock WMTR has no new wire generation.
    // Disable this whole DEV epoch instead of treating a reused value as new proof.
    for (size_t i = 0; i < tags->used; ++i)
        if (tags->seen[i] == layer) { tags->invalid = true; return false; }
    if (!hwnd || hwnd > UINT32_MAX || !view || !layer || tags->used == FXFG_DEV_TAG_MAX) {
        tags->invalid = true;
        return false;
    }
    tags->seen[tags->used++] = layer;
    // Shared codec with fxfg_wmtr_binding.py: the domain is 8 bytes.
    uint8_t message[32] = {'F','X','F','G','W','7','2',1};
    const uint64_t words[] = {hwnd, view, layer};
    for (size_t i = 0; i < 3; ++i)
        for (size_t j = 0; j < 8; ++j)
            message[8 + i * 8 + j] = (uint8_t)(words[i] >> (56 - 8 * j));
    CCHmac(kCCHmacAlgSHA256, key, FXFG_DEV_TAG_BYTES, message, sizeof message, out);
    return true;
}

#endif
