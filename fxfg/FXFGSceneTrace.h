#include <stdint.h>

typedef struct {
    uint64_t context;
    unsigned remaining;
} FXFGSceneTrace;

void fxfg_scene_trace_start(FXFGSceneTrace *trace);
void fxfg_scene_observe(FXFGSceneTrace *trace, uint16_t call, const void *payload, uint32_t size);
