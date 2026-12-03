#include <stdint.h>
#include <stdio.h>

typedef void (*shuffle_case)(const uint32_t *, const uint32_t *, uint32_t *, uint32_t *);
extern const shuffle_case shufps_cases[256];
extern void shufps_count_block(const uint32_t *, uint32_t *);

int main(void)
{
    const uint32_t left[4] = {0x43bf0a91, 0x80000000, 0x7fc01234, 0x1fc00001};
    const uint32_t right[4] = {0xd12960e7, 0x00000001, 0x80000100, 0x7fc05678};
    uint32_t same[4], mixed[4];

    shufps_count_block(left, same);
    for (unsigned int lane = 0; lane < 4; ++lane)
        if (same[lane] != left[2]) return 1;
    for (unsigned int imm = 0; imm < 256; ++imm)
    {
        shufps_cases[imm](left, right, same, mixed);
        for (unsigned int lane = 0; lane < 4; ++lane)
        {
            const unsigned int pick = (imm >> (lane * 2)) & 3;
            const uint32_t expected = lane < 2 ? left[pick] : right[pick];
            if (same[lane] != left[pick] || mixed[lane] != expected)
            {
                fprintf(stderr, "SHUFPS selector %u lane %u failed\n", imm, lane);
                return 1;
            }
        }
    }
    puts("All 256 SHUFPS selectors passed with matching and distinct sources");
    return 0;
}
