// Scheduling adapted from FG-Metal, Apache-2.0; see vendor/fg-metal/README.md.
#import "FXFGOpticalFlow.h"
#include <math.h>
typedef struct { uint32_t level, numLevels, sceneChanged, reserved; } FfxOpticalFlowParams;

static id<MTLTexture> make_tex(id<MTLDevice> dev, MTLPixelFormat fmt, int w, int h,
                               MTLTextureUsage usage, MTLStorageMode storage) {
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt
                                                                                    width:(NSUInteger)w
                                                                                   height:(NSUInteger)h
                                                                                mipmapped:NO];
    desc.usage = usage;
    desc.storageMode = storage;
    return [dev newTextureWithDescriptor:desc];
}

typedef struct {
    id<MTLComputePipelineState> prepareLuma;
    id<MTLComputePipelineState> downsample2x;
    id<MTLComputePipelineState> computeV5;
    id<MTLComputePipelineState> filterV5;
    id<MTLComputePipelineState> scaleV5;
    id<MTLComputePipelineState> exportRG16F;

    id<MTLTexture> lumaA[5];
    id<MTLTexture> lumaB[5];
    id<MTLTexture> ofSeed[5];
    id<MTLTexture> ofPing[5];
    id<MTLTexture> ofPong[5];
    id<MTLTexture> mvRG16F;
} FfxOFContext;

static BOOL encode_prepare_pyramid(id<MTLCommandBuffer> cb, FfxOFContext *ctx,
                                   id<MTLTexture> bgraTex, id<MTLTexture> __strong lumaLevels[5]) {
    id<MTLComputeCommandEncoder> enc = [cb computeCommandEncoder];
    if (!enc) return NO;

    [enc setComputePipelineState:ctx->prepareLuma];
    [enc setTexture:bgraTex atIndex:0];
    [enc setTexture:lumaLevels[0] atIndex:1];
    NSUInteger w0 = lumaLevels[0].width;
    NSUInteger h0 = lumaLevels[0].height;
    // 2x2 pixels per thread, 8x8 threadgroup -> 16x16 pixels per group
    [enc dispatchThreadgroups:MTLSizeMake((w0 + 15) / 16, (h0 + 15) / 16, 1)
        threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];

    [enc memoryBarrierWithScope:MTLBarrierScopeTextures];
    [enc setComputePipelineState:ctx->downsample2x];
    for (int lvl = 0; lvl < 4; lvl++) {
        [enc setTexture:lumaLevels[lvl] atIndex:0];
        [enc setTexture:lumaLevels[lvl + 1] atIndex:1];
        NSUInteger dw = lumaLevels[lvl + 1].width;
        NSUInteger dh = lumaLevels[lvl + 1].height;
        [enc dispatchThreadgroups:MTLSizeMake((dw + 7) / 8, (dh + 7) / 8, 1)
            threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];
        [enc memoryBarrierWithScope:MTLBarrierScopeTextures];
    }

    [enc endEncoding];
    return YES;
}

static BOOL encode_optical_flow(id<MTLCommandBuffer> cb, FfxOFContext *ctx,
                                id<MTLTexture> __strong firstLuma[5], id<MTLTexture> __strong secondLuma[5]) {
    id<MTLComputeCommandEncoder> enc = [cb computeCommandEncoder];
    if (!enc) return NO;

    for (int lvl = 4; lvl >= 0; lvl--) {
        FfxOpticalFlowParams params = {(uint32_t)lvl, 5u, 0u, 0u};

        // Compute at level `lvl`
        [enc setComputePipelineState:ctx->computeV5];
        [enc setTexture:firstLuma[lvl] atIndex:0];
        [enc setTexture:secondLuma[lvl] atIndex:1];
        [enc setTexture:ctx->ofSeed[lvl] atIndex:2];
        [enc setTexture:ctx->ofPing[lvl] atIndex:3];
        [enc setBytes:&params length:sizeof(params) atIndex:0];
        NSUInteger lw = firstLuma[lvl].width;
        NSUInteger lh = firstLuma[lvl].height;
        // Each threadgroup covers 16x16 pixels (2x2 of 8x8 blocks)
        [enc dispatchThreadgroups:MTLSizeMake((lw + 15) / 16, (lh + 15) / 16, 1)
            threadsPerThreadgroup:MTLSizeMake(64, 1, 1)];

        [enc memoryBarrierWithScope:MTLBarrierScopeTextures];
        // Filter at level `lvl`: ping -> pong
        [enc setComputePipelineState:ctx->filterV5];
        [enc setTexture:ctx->ofPing[lvl] atIndex:0];
        [enc setTexture:ctx->ofPong[lvl] atIndex:1];
        NSUInteger ofW = ctx->ofPong[lvl].width;
        NSUInteger ofH = ctx->ofPong[lvl].height;
        [enc dispatchThreadgroups:MTLSizeMake((ofW + 7) / 8, (ofH + 7) / 8, 1)
            threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];

        [enc memoryBarrierWithScope:MTLBarrierScopeTextures];
        // Scale coarse level `lvl` -> fine level `lvl - 1`
        if (lvl > 0) {
            [enc setComputePipelineState:ctx->scaleV5];
            [enc setTexture:firstLuma[lvl] atIndex:0];
            [enc setTexture:secondLuma[lvl] atIndex:1];
            [enc setTexture:ctx->ofPong[lvl] atIndex:2];
            [enc setTexture:ctx->ofSeed[lvl - 1] atIndex:3];
            [enc setBytes:&params length:sizeof(params) atIndex:0];
            NSUInteger fineW = ctx->ofPing[lvl - 1].width;
            NSUInteger fineH = ctx->ofPing[lvl - 1].height;
            [enc dispatchThreadgroups:MTLSizeMake((fineW + 3) / 4, (fineH + 3) / 4, 1)
                threadsPerThreadgroup:MTLSizeMake(4, 4, 4)];
            [enc memoryBarrierWithScope:MTLBarrierScopeTextures];
        }
    }

    // Export L0 ofPong (RG16Sint) -> mvRG16F (RG16Float)
    [enc setComputePipelineState:ctx->exportRG16F];
    [enc setTexture:ctx->ofPong[0] atIndex:0];
    [enc setTexture:ctx->mvRG16F atIndex:1];
    NSUInteger mvW = ctx->mvRG16F.width;
    NSUInteger mvH = ctx->mvRG16F.height;
    [enc dispatchThreadgroups:MTLSizeMake((mvW + 7) / 8, (mvH + 7) / 8, 1)
        threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];

    [enc endEncoding];
    return YES;
}


@implementation FXFGOpticalFlow {
    FfxOFContext _ctx;
    id<MTLCommandQueue> _queue;
    id<MTLComputePipelineState> _convert;
    id<MTLTexture> _motion;
}
- (instancetype)initWithLibrary:(id<MTLLibrary>)library
                           queue:(id<MTLCommandQueue>)queue
                       colorSize:(MTLSize)c depthSize:(MTLSize)d
                           error:(NSError **)error {
    if (!(self = [super init])) return nil;
    id<MTLDevice> dev = queue.device;
    if (!dev || library.device != dev || !c.width || !c.height || !d.width || !d.height ||
        c.depth != 1 || d.depth != 1 || c.width > 8192 || c.height > 8192 ||
        d.width > 8192 || d.height > 8192) return nil;
    _queue = queue;
    NSArray<NSString *> *names = @[@"ffx_of_prepare_luma", @"ffx_of_downsample_luma_2x",
        @"ffx_of_compute_v5", @"ffx_of_filter_v5", @"ffx_of_scale_v5", @"ffx_of_export_rg16f",
        @"fxfg_motion_to_depth"];
    id<MTLComputePipelineState> __strong *psos[] = {&_ctx.prepareLuma, &_ctx.downsample2x,
        &_ctx.computeV5, &_ctx.filterV5, &_ctx.scaleV5, &_ctx.exportRG16F, &_convert};
    for (NSUInteger i = 0; i < names.count; i++) {
        id<MTLFunction> f = [library newFunctionWithName:names[i]];
        if (!f || !(*psos[i] = [dev newComputePipelineStateWithFunction:f error:error]) ||
            (*psos[i]).maxTotalThreadsPerThreadgroup < 64) return nil;
    }
    if (_ctx.computeV5.threadExecutionWidth != 32) return nil;
    int w = (int)c.width, h = (int)c.height;
    MTLTextureUsage u = MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite;
    for (int l = 0; l < 5; l++) {
        int bw = (w+7)/8, bh = (h+7)/8;
        _ctx.lumaA[l] = make_tex(dev, MTLPixelFormatR8Uint, w, h, u, MTLStorageModePrivate);
        _ctx.lumaB[l] = make_tex(dev, MTLPixelFormatR8Uint, w, h, u, MTLStorageModePrivate);
        _ctx.ofSeed[l] = make_tex(dev, MTLPixelFormatRG16Sint, bw, bh, u, MTLStorageModePrivate);
        _ctx.ofPing[l] = make_tex(dev, MTLPixelFormatRG16Sint, bw, bh, u, MTLStorageModePrivate);
        _ctx.ofPong[l] = make_tex(dev, MTLPixelFormatRG16Sint, bw, bh, u, MTLStorageModePrivate);
        if (!_ctx.lumaA[l] || !_ctx.lumaB[l] || !_ctx.ofSeed[l] || !_ctx.ofPing[l] || !_ctx.ofPong[l]) return nil;
        w = (w+1)/2; h = (h+1)/2;
    }
    _ctx.mvRG16F = make_tex(dev, MTLPixelFormatRG16Float, ((int)c.width+7)/8,
        ((int)c.height+7)/8, u, MTLStorageModePrivate);
    _motion = make_tex(dev, MTLPixelFormatRG16Float, (int)d.width, (int)d.height,
        u, MTLStorageModePrivate);
    return _ctx.mvRG16F && _motion ? self : nil;
}

static BOOL color_usable(id<MTLTexture> t, id<MTLTexture> luma) {
    return t.device == luma.device && t.textureType == MTLTextureType2D && t.sampleCount == 1 &&
        (t.pixelFormat == MTLPixelFormatBGRA8Unorm || t.pixelFormat == MTLPixelFormatRGB10A2Unorm) &&
        t.width == luma.width && t.height == luma.height &&
        (t.usage & MTLTextureUsageShaderRead) && !t.framebufferOnly &&
        t.storageMode != MTLStorageModeMemoryless && t.hazardTrackingMode != MTLHazardTrackingModeUntracked;
}
- (id<MTLTexture>)encodeMotionOn:(id<MTLCommandBuffer>)cb
                        previous:(id<MTLTexture>)prev current:(id<MTLTexture>)curr
                           depth:(id<MTLTexture>)depth
                         viewport:(FXFGColorViewport)v {
    if (cb.commandQueue != _queue || cb.status != MTLCommandBufferStatusNotEnqueued ||
        prev == curr || prev.pixelFormat != curr.pixelFormat || !color_usable(prev, _ctx.lumaA[0]) || !color_usable(curr, _ctx.lumaA[0]) ||
        depth.device != _queue.device || depth.textureType != MTLTextureType2D ||
        depth.pixelFormat != MTLPixelFormatR32Float || depth.width != _motion.width ||
        depth.height != _motion.height || depth.framebufferOnly ||
        depth.storageMode == MTLStorageModeMemoryless ||
        depth.hazardTrackingMode == MTLHazardTrackingModeUntracked ||
        !(depth.usage & MTLTextureUsageShaderRead) ||
        !isfinite(v.x) || !isfinite(v.y) || !isfinite(v.width) || !isfinite(v.height) ||
        v.x < 0 || v.y < 0 || v.width < 1 || v.height < 1 ||
        (double)v.x + v.width > curr.width || (double)v.y + v.height > curr.height) return nil;
    if (!encode_prepare_pyramid(cb, &_ctx, prev, _ctx.lumaA) ||
        !encode_prepare_pyramid(cb, &_ctx, curr, _ctx.lumaB) ||
        !encode_optical_flow(cb, &_ctx, _ctx.lumaB, _ctx.lumaA)) return nil;
    id<MTLComputeCommandEncoder> enc = [cb computeCommandEncoder];
    if (!enc) return nil;
    [enc setComputePipelineState:_convert];
    [enc setTexture:_ctx.mvRG16F atIndex:0];
    [enc setTexture:_motion atIndex:1];
    [enc setTexture:depth atIndex:2];
    [enc setBytes:&v length:sizeof(v) atIndex:0];
    [enc dispatchThreadgroups:MTLSizeMake((_motion.width+7)/8, (_motion.height+7)/8, 1)
           threadsPerThreadgroup:MTLSizeMake(8, 8, 1)];
    [enc endEncoding];
    return _motion;
}
@end
