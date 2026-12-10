#include <stdint.h>
#import <Metal/Metal.h>

typedef struct {
    uint64_t context;
    uint64_t presents, submissions;
    unsigned remaining, detailRemaining;
    BOOL armed, attempted;

} FXFGSceneTrace;

void fxfg_scene_trace_start(FXFGSceneTrace *trace);
void fxfg_scene_observe(FXFGSceneTrace *trace, uint16_t call, const void *payload, uint32_t size);

BOOL fxfg_scene_trace_active(FXFGSceneTrace *trace);
void fxfg_scene_offscreen_present(FXFGSceneTrace *trace, id<MTLCommandBuffer> cb,
                                  id<MTLTexture> texture, uint64_t generation, uint64_t frame);
