#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>
#import <objc/runtime.h>
#include <stdatomic.h>

#define WINEMETAL_API
#include "winemetal_thunks.h"
#include "FXFGSceneTrace.h"

static const char identityKey;
static atomic_uint_fast64_t nextIdentity;
static atomic_uint contextCount;

static uint64_t identity(id object) {
    if (!object) return 0;
    NSNumber *value = objc_getAssociatedObject(object, &identityKey);
    if (!value) {
        value = @(atomic_fetch_add_explicit(&nextIdentity, 1, memory_order_relaxed) + 1);
        objc_setAssociatedObject(object, &identityKey, value, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
    return value.unsignedLongLongValue;
}

void fxfg_scene_trace_start(FXFGSceneTrace *trace) {
    const char *mode = getenv("PROTON_FX_FXFG_SCENE_TRACE");
    if (!mode || strcmp(mode, "1") || atomic_fetch_add_explicit(&contextCount, 1, memory_order_relaxed) >= 12)
        return;
    trace->context = atomic_fetch_add_explicit(&nextIdentity, 1, memory_order_relaxed) + 1;
    trace->remaining = 4096;
}

static BOOL inPayload(const void *payload, size_t extent, const void *value, size_t length) {
    uintptr_t base = (uintptr_t)payload, start = (uintptr_t)value;
    return start >= base && start - base <= extent && length <= extent - (start - base);
}

static void recordTexture(FXFGSceneTrace *trace, const char *role, uint64_t encoder,
                          id<MTLTexture> texture, unsigned slot, unsigned detail) {
    if (!trace->remaining || !texture || ![texture conformsToProtocol:@protocol(MTLTexture)]) return;
    id<MTLTexture> allocation = texture;
    while (allocation.parentTexture) allocation = allocation.parentTexture;
    --trace->remaining;
    fprintf(stderr, "fxfg-scene texture ctx=%llu enc=%llu role=%s view=%llu alloc=%llu fmt=%lu width=%lu height=%lu samples=%lu slot=%u detail=%u\n",
            trace->context, encoder, role, identity(texture), identity(allocation),
            texture.pixelFormat, texture.width, texture.height, texture.sampleCount, slot, detail);
}

static void recordBindings(FXFGSceneTrace *trace, uint16_t call, const void *payload, size_t size) {
    const struct unixcall_generic_obj_cmd_noret *params = payload;
    uint64_t encoder = identity((__bridge id)(void *)params->encoder);
    const struct wmtcmd_base *cmd = params->cmd_head.ptr;
    size_t visited = 0;
    while (trace->remaining && visited++ < size / sizeof(*cmd) && inPayload(payload, size, cmd, sizeof(*cmd))) {
#define RECORD(kind, structure, member, role, slot, detail) do { \
    if (cmd->type == (kind) && inPayload(payload, size, cmd, sizeof(struct structure))) { \
        const struct structure *entry = (const void *)cmd; \
        recordTexture(trace, role, encoder, (__bridge id)(void *)entry->member, (slot), (detail)); \
    } \
} while (0)
        if (call == 37) {
            RECORD(WMTComputeCommandSetTexture, wmtcmd_compute_settexture, texture, "compute-bind", entry->index, 0);
            RECORD(WMTComputeCommandUseResource, wmtcmd_compute_useresource, resource, "compute-use", 0, entry->usage);
        } else {
            RECORD(WMTRenderCommandSetFragmentTexture, wmtcmd_render_settexture, texture, "fragment-bind", entry->index, 0);
            RECORD(WMTRenderCommandUseResource, wmtcmd_render_useresource, resource, "render-use", entry->stages, entry->usage);
        }
#undef RECORD
        cmd = cmd->next.ptr;
    }
}

void fxfg_scene_observe(FXFGSceneTrace *trace, uint16_t call, const void *payload, uint32_t size) {
    if (call == 37 || call == 38) {
        recordBindings(trace, call, payload, size);
        return;
    }
    if (call == 31 || call == 32) {
        const struct unixcall_generic_obj_uint64_obj_ret *params = payload;
        if (!params->ret) return;
        id<MTLCommandBuffer> cb = (__bridge id)(void *)params->handle;
        uint64_t encoder = identity((__bridge id)(void *)params->ret);
        --trace->remaining;
        fprintf(stderr, "fxfg-scene pass ctx=%llu enc=%llu cb=%llu queue=%llu kind=%s\n",
                trace->context, encoder, identity(cb), identity(cb.commandQueue),
                call == 31 ? "compute" : "render");
        if (call == 32) {
            const struct WMTRenderPassInfo *pass = (const void *)(uintptr_t)params->arg;
            if (!inPayload(payload, size, pass, sizeof(*pass))) return;
            recordTexture(trace, "depth", encoder, (__bridge id)(void *)pass->depth.texture,
                          pass->depth.level, pass->depth.store_action);
            for (unsigned i = 0; i < 8; ++i) {
                recordTexture(trace, "color", encoder, (__bridge id)(void *)pass->colors[i].texture,
                              i, pass->colors[i].store_action);
                recordTexture(trace, "resolve", encoder, (__bridge id)(void *)pass->colors[i].resolve_texture, i, 0);
            }
        }
        return;
    }
    const struct unixcall_generic_obj_obj_noret *params = payload;
    id<MTLCommandBuffer> cb = (__bridge id)(void *)params->handle;
    id<CAMetalDrawable> drawable = (__bridge id)(void *)params->arg;
    if (![drawable conformsToProtocol:@protocol(CAMetalDrawable)]) return;
    --trace->remaining;
    fprintf(stderr, "fxfg-scene present ctx=%llu cb=%llu queue=%llu layer=%llu texture=%llu\n",
            trace->context, identity(cb), identity(cb.commandQueue), identity(drawable.layer),
            identity(drawable.texture));
}
