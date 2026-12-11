#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>
#import <objc/runtime.h>
#include <stdatomic.h>

#define WINEMETAL_API
#include "winemetal_thunks.h"
#include "FXFGSceneTrace.h"
#include "FXFGControl.h"

static const char identityKey;
static atomic_uint_fast64_t nextIdentity;
static atomic_uint contextCount;

static uint64_t identity(id object) {
    if (!object) return 0;
    NSNumber *value = objc_getAssociatedObject(object, &identityKey);
    if (!value) @synchronized(object) {
        value = objc_getAssociatedObject(object, &identityKey);
        if (!value) {
            value = @(atomic_fetch_add_explicit(&nextIdentity, 1, memory_order_relaxed) + 1);
            objc_setAssociatedObject(object, &identityKey, value, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
    }
    return value.unsignedLongLongValue;
}

static void claimTrace(FXFGSceneTrace *trace) {
    trace->attempted = YES;
    if (atomic_fetch_add_explicit(&contextCount, 1, memory_order_relaxed) >= 12) return;
    trace->context = atomic_fetch_add_explicit(&nextIdentity, 1, memory_order_relaxed) + 1;
    trace->remaining = 4096;
    trace->detailRemaining = 3072;
}

void fxfg_scene_trace_start(FXFGSceneTrace *trace) {
    const char *mode = getenv("PROTON_FX_FXFG_SCENE_TRACE");
    if (!mode || (strcmp(mode, "1") && strcmp(mode, "armed"))) return;
    trace->armed = strcmp(mode,"armed") == 0;
    if (!trace->armed) claimTrace(trace);
}

BOOL fxfg_scene_trace_active(FXFGSceneTrace *trace) {
    if (trace->armed) {
        if (!fxfg_experiment_requested()) return NO;
        if (!trace->attempted) claimTrace(trace);
    }
    return trace->remaining != 0;
}

static BOOL takeDetail(FXFGSceneTrace *trace) {
    if (!trace->detailRemaining || !trace->remaining) return NO;
    --trace->detailRemaining; --trace->remaining;
    return YES;
}

static uint64_t allocationID(id<MTLTexture> view) {
    if (!view || ![view conformsToProtocol:@protocol(MTLTexture)]) return 0;
    while (view.parentTexture) view = view.parentTexture;
    return identity(view);
}

void fxfg_scene_offscreen_present(FXFGSceneTrace *trace, id<MTLCommandBuffer> cb,
                                  id<MTLTexture> texture, uint64_t generation, uint64_t frame) {
    if (!fxfg_scene_trace_active(trace) || !cb || !texture || !generation || !frame) return;
    --trace->remaining;
    fprintf(stderr, "fxfg-scene offscreen ctx=%llu present=%llu cb=%llu queue=%llu generation=%llu frame=%llu alloc=%llu\n",
        trace->context,++trace->presents,identity(cb),identity(cb.commandQueue),generation,frame,allocationID(texture));
}

static BOOL inPayload(const void *payload, size_t extent, const void *value, size_t length) {
    uintptr_t base = (uintptr_t)payload, start = (uintptr_t)value;
    return start >= base && start - base <= extent && length <= extent - (start - base);
}

static void recordTexture(FXFGSceneTrace *trace, const char *role, uint64_t encoder,
                          id<MTLTexture> texture, unsigned slot, unsigned detail,
                          unsigned level, unsigned slice, unsigned plane) {
    if (!texture || ![texture conformsToProtocol:@protocol(MTLTexture)] || !takeDetail(trace)) return;
    fprintf(stderr, "fxfg-scene texture ctx=%llu enc=%llu role=%s view=%llu alloc=%llu fmt=%lu width=%lu height=%lu samples=%lu slot=%u detail=%u level=%u slice=%u plane=%u\n",
            trace->context, encoder, role, identity(texture), allocationID(texture),
            texture.pixelFormat, texture.width, texture.height, texture.sampleCount, slot, detail,
            level,slice,plane);
}

static void recordBindings(FXFGSceneTrace *trace, uint16_t call, const void *payload, size_t size) {
    if (size < sizeof(struct unixcall_generic_obj_cmd_noret)) return;
    const struct unixcall_generic_obj_cmd_noret *params = payload;
    uint64_t encoder = identity((__bridge id)(void *)params->encoder);
    const struct wmtcmd_base *cmd = params->cmd_head.ptr;
    size_t visited = 0;
    while (trace->detailRemaining && trace->remaining && visited++ < size / sizeof(*cmd) && inPayload(payload, size, cmd, sizeof(*cmd))) {
#define RECORD(kind, structure, member, role, slot, detail) do { \
    if (cmd->type == (kind) && inPayload(payload, size, cmd, sizeof(struct structure))) { \
        const struct structure *entry = (const void *)cmd; \
        recordTexture(trace, role, encoder, (__bridge id)(void *)entry->member, (slot), (detail), 0, 0, 0); \
    } \
} while (0)
        if (call == 36) {
            if (cmd->type == WMTBlitCommandCopyFromTextureToTexture &&
                inPayload(payload,size,cmd,sizeof(struct wmtcmd_blit_copy_from_texture_to_texture)) &&
                takeDetail(trace)) {
                const struct wmtcmd_blit_copy_from_texture_to_texture *copy = (const void *)cmd;
                fprintf(stderr,"fxfg-scene copy ctx=%llu enc=%llu src=%llu dst=%llu src_level=%u src_slice=%u dst_level=%u dst_slice=%u\n",
                    trace->context,encoder,allocationID((__bridge id)(void *)copy->src),
                    allocationID((__bridge id)(void *)copy->dst),copy->src_level,copy->src_slice,
                    copy->dst_level,copy->dst_slice);
            }
        } else if (call == 37) {
            if (cmd->type == WMTComputeCommandSetPSO &&
                inPayload(payload,size,cmd,sizeof(struct wmtcmd_compute_setpso)) && takeDetail(trace))
                fprintf(stderr,"fxfg-scene pipeline ctx=%llu enc=%llu pso=%llu stage=compute\n",trace->context,encoder,
                    identity((__bridge id)(void *)((const struct wmtcmd_compute_setpso *)cmd)->pso));
            if ((cmd->type == WMTComputeCommandDispatch || cmd->type == WMTComputeCommandDispatchThreads ||
                 cmd->type == WMTComputeCommandDispatchIndirect) && takeDetail(trace))
                fprintf(stderr,"fxfg-scene work ctx=%llu enc=%llu stage=compute op=%u\n",trace->context,encoder,(unsigned)cmd->type);
            RECORD(WMTComputeCommandSetTexture, wmtcmd_compute_settexture, texture, "compute-bind", entry->index, 0);
            RECORD(WMTComputeCommandUseResource, wmtcmd_compute_useresource, resource, "compute-use", 0, entry->usage);
        } else {
            if (cmd->type == WMTRenderCommandSetPSO &&
                inPayload(payload,size,cmd,sizeof(struct wmtcmd_render_setpso)) && takeDetail(trace))
                fprintf(stderr,"fxfg-scene pipeline ctx=%llu enc=%llu pso=%llu stage=render\n",trace->context,encoder,
                    identity((__bridge id)(void *)((const struct wmtcmd_render_setpso *)cmd)->pso));
            if ((cmd->type >= WMTRenderCommandDraw && cmd->type <= WMTRenderCommandDrawMeshThreadgroupsIndirect)
                && takeDetail(trace))
                fprintf(stderr,"fxfg-scene work ctx=%llu enc=%llu stage=render op=%u\n",trace->context,encoder,(unsigned)cmd->type);
            RECORD(WMTRenderCommandSetFragmentTexture, wmtcmd_render_settexture, texture, "fragment-bind", entry->index, 0);
            RECORD(WMTRenderCommandUseResource, wmtcmd_render_useresource, resource, "render-use", entry->stages, entry->usage);
        }
#undef RECORD
        cmd = cmd->next.ptr;
    }
}

void fxfg_scene_observe(FXFGSceneTrace *trace, uint16_t call, const void *payload, uint32_t size) {
    if (!fxfg_scene_trace_active(trace)) return;
    if (call == 36 || call == 37 || call == 38) {
        recordBindings(trace, call, payload, size);
        return;
    }
    if (call == 58 && size >= sizeof(struct unixcall_mtlcommandbuffer_temporal_scale)) {
        const struct unixcall_mtlcommandbuffer_temporal_scale *params = payload;
        const struct WMTFXTemporalScalerProps *props = params->props.ptr;
        if (!inPayload(payload, size, props, sizeof(*props))) return;
        id<MTLCommandBuffer> cb = (__bridge id)(void *)params->cmdbuf;
        --trace->remaining;
        fprintf(stderr, "fxfg-scene temporal ctx=%llu cb=%llu queue=%llu scaler=%llu "
                "color=%llu depth=%llu motion=%llu output=%llu width=%u height=%u "
                "depth_reversed=%d reset=%d motion_scale_x=%g motion_scale_y=%g jitter_x=%g jitter_y=%g\n",
                trace->context, identity(cb), identity(cb.commandQueue), identity((__bridge id)(void *)params->scaler),
                allocationID((__bridge id)(void *)params->color), allocationID((__bridge id)(void *)params->depth),
                allocationID((__bridge id)(void *)params->motion), allocationID((__bridge id)(void *)params->output),
                props->input_content_width, props->input_content_height, props->depth_reversed, props->reset,
                props->motion_vector_scale_x, props->motion_vector_scale_y, props->jitter_offset_x, props->jitter_offset_y);
        return;
    }
    if (call == 12 && size >= sizeof(struct unixcall_generic_obj_noret)) {
        const struct unixcall_generic_obj_noret *params = payload;
        id<MTLCommandBuffer> cb = (__bridge id)(void *)params->handle;
        --trace->remaining;
        fprintf(stderr,"fxfg-scene submit ctx=%llu submission=%llu cb=%llu queue=%llu\n",
            trace->context,++trace->submissions,identity(cb),identity(cb.commandQueue));
        return;
    }
    if (call == 33 && size >= sizeof(struct unixcall_generic_obj_noret)) {
        if (takeDetail(trace)) fprintf(stderr,"fxfg-scene end ctx=%llu enc=%llu\n",trace->context,
            identity((__bridge id)(void *)((const struct unixcall_generic_obj_noret *)payload)->handle));
        return;
    }
    if (call == 30 || call == 31 || call == 32 || call == 129) {
        const struct unixcall_generic_obj_uint64_obj_ret *params = payload;
        id<MTLCommandBuffer> cb;
        uint64_t encoder;
        if (call == 129) {
            if (size < sizeof(struct unixcall_mtlcommandbuffer_blitcommandencoderwithsamplebuffers)) return;
            const struct unixcall_mtlcommandbuffer_blitcommandencoderwithsamplebuffers *p = payload;
            cb = (__bridge id)(void *)p->cmdbuf;
            encoder = identity((__bridge id)(void *)p->ret);
        } else if (call == 30) {
            if (size < sizeof(struct unixcall_generic_obj_obj_ret)) return;
            const struct unixcall_generic_obj_obj_ret *p = payload;
            cb = (__bridge id)(void *)p->handle;
            encoder = identity((__bridge id)(void *)p->ret);
        } else {
            if (size < sizeof(*params)) return;
            cb = (__bridge id)(void *)params->handle;
            encoder = identity((__bridge id)(void *)params->ret);
        }
        if (!encoder || !takeDetail(trace)) return;
        fprintf(stderr, "fxfg-scene pass ctx=%llu enc=%llu cb=%llu queue=%llu kind=%s\n",
                trace->context, encoder, identity(cb), identity(cb.commandQueue),
                call == 31 ? "compute" : call == 32 ? "render" : "blit");
        if (call == 32) {
            const struct WMTRenderPassInfo *pass = (const void *)(uintptr_t)params->arg;
            if (!inPayload(payload, size, pass, sizeof(*pass))) return;
            recordTexture(trace, "depth", encoder, (__bridge id)(void *)pass->depth.texture,
                          0, pass->depth.store_action, pass->depth.level, pass->depth.slice, pass->depth.depth_plane);
            for (unsigned i = 0; i < 8; ++i) {
                recordTexture(trace, "color", encoder, (__bridge id)(void *)pass->colors[i].texture,
                              i, pass->colors[i].store_action, pass->colors[i].level,
                              pass->colors[i].slice, pass->colors[i].depth_plane);
                recordTexture(trace, "resolve", encoder, (__bridge id)(void *)pass->colors[i].resolve_texture, i,
                              pass->colors[i].store_action, pass->colors[i].resolve_level,
                              pass->colors[i].resolve_slice, pass->colors[i].resolve_depth_plane);
            }
        }
        return;
    }
    if ((call != 47 && call != 48) || size < sizeof(struct unixcall_generic_obj_obj_noret)) return;
    const struct unixcall_generic_obj_obj_noret *params = payload;
    id<MTLCommandBuffer> cb = (__bridge id)(void *)params->handle;
    id<CAMetalDrawable> drawable = (__bridge id)(void *)params->arg;
    if (![drawable conformsToProtocol:@protocol(CAMetalDrawable)]) return;
    --trace->remaining;
    fprintf(stderr, "fxfg-scene present ctx=%llu present=%llu cb=%llu queue=%llu layer=%llu texture=%llu alloc=%llu\n",
            trace->context, ++trace->presents, identity(cb), identity(cb.commandQueue), identity(drawable.layer),
            identity(drawable.texture),allocationID(drawable.texture));
}
