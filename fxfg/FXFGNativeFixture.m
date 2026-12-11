#import "FXFGNativeFixture.h"
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#include <stdatomic.h>
#include <stdio.h>

// The controlled object/depth values are from tests/fxfg_gpu.m. A single
// fullscreen render pass writes the synthetic color/depth/motion on the FX
// offscreen target; no compute write compatibility or pixel readback needed.
static const CFTimeInterval fixtureRefreshPeriod = 1.0 / 120.0;

static NSString *const oracle =
@"#include <metal_stdlib>\n"
 "using namespace metal;\n"
 "struct Result { half4 color [[color(0)]]; float depth [[color(1)]]; half2 motion [[color(2)]]; };\n"
 "vertex float4 oracle_vs(uint i [[vertex_id]]) {\n"
 "    float2 p = float2(i == 1 ? 3 : -1, i == 2 ? 3 : -1); return float4(p,0,1);\n"
 "}\n"
 "fragment Result oracle_fs(float4 p [[position]], constant uint &index [[buffer(0)]]) {\n"
 "    uint phase = index % 64; float center = 700.0 + min(phase,64-phase)*16.0;\n"
 "    bool object = abs(p.x-center)<120.0 && abs(p.y-540.0)<160.0;\n"
 "    bool grid = ((uint(p.x)/32 + uint(p.y)/32)&1) == 1;\n"
 "    half4 c = object ? half4(grid ? 0.95 : 0.72,0.12,0.05,1) : half4(grid ? 0.2 : 0.28,0.3,0.4,1);\n"
 "    float z = object ? 2.0 : 8.0;\n"
 "    float dx = phase > 0 && phase <= 32 ? -16.0 : 16.0;\n"
 "    return {c, 100.0/99.9 - 10.0/(99.9*z), half2(object ? dx : 0.0,0.0)};\n"
 "}\n";

static id<MTLTexture> fixtureTexture(id<MTLTexture> like, MTLPixelFormat format) {
    MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format
        width:like.width height:like.height mipmapped:NO];
    d.storageMode = MTLStorageModePrivate;
    d.usage = MTLTextureUsageShaderRead | MTLTextureUsageRenderTarget;
    d.hazardTrackingMode = MTLHazardTrackingModeTracked;
    return [like.device newTextureWithDescriptor:d];
}

@implementation FXFGNativeFixture {
    id<MTLRenderPipelineState> _pipeline;
    id<MTLTexture> _depth, _motion;
    uint64_t _last, _anchorFrame;
    CFTimeInterval _anchorTime;
    _Atomic(double) _phaseCorrection;
    unsigned _rate;
}
- (instancetype)initWithColor:(id<MTLTexture>)color {
    if (!(self=[super init]) || color.width!=1920 || color.height!=1080 ||
        (color.pixelFormat!=MTLPixelFormatRGB10A2Unorm && color.pixelFormat!=MTLPixelFormatBGRA8Unorm))
        return nil;
    atomic_init(&_phaseCorrection, NAN);
    NSError *error = nil;
    id<MTLLibrary> lib = [color.device newLibraryWithSource:oracle options:nil error:&error];
    if (!lib) return nil;
    MTLRenderPipelineDescriptor *d = [MTLRenderPipelineDescriptor new];
    d.vertexFunction = [lib newFunctionWithName:@"oracle_vs"];
    d.fragmentFunction = [lib newFunctionWithName:@"oracle_fs"];
    d.colorAttachments[0].pixelFormat = color.pixelFormat;
    d.colorAttachments[1].pixelFormat = MTLPixelFormatR32Float;
    d.colorAttachments[2].pixelFormat = MTLPixelFormatRG16Float;
    _pipeline = [color.device newRenderPipelineStateWithDescriptor:d error:&error];
    _depth = fixtureTexture(color,MTLPixelFormatR32Float);
    _motion = fixtureTexture(color,MTLPixelFormatRG16Float);
    return _pipeline && _depth && _motion ? self : nil;
}
- (FXFGOffscreenScene *)encodeOn:(id<MTLCommandBuffer>)buffer color:(id<MTLTexture>)color
                            pair:(FXFGOffscreenColors)pair rate:(unsigned)rate realTargetAt:(CFTimeInterval *)realTarget {
    *realTarget = 0;
    if ((rate!=30 && rate!=60) || buffer.status!=MTLCommandBufferStatusNotEnqueued ||
        !pair.currentColor.frame || color.width!=_depth.width || color.height!=_depth.height || color.device!=_depth.device)
        return nil;
    MTLRenderPassDescriptor *pass = [MTLRenderPassDescriptor renderPassDescriptor];
    NSArray<id<MTLTexture>> *textures = @[color,_depth,_motion];
    for (NSUInteger i=0; i<textures.count; i++) {
        pass.colorAttachments[i].texture = textures[i];
        pass.colorAttachments[i].loadAction = MTLLoadActionDontCare;
        pass.colorAttachments[i].storeAction = MTLStoreActionStore;
    }
    id<MTLRenderCommandEncoder> e = [buffer renderCommandEncoderWithDescriptor:pass];
    if (!e) return nil;
    uint32_t phase = (uint32_t)(pair.currentColor.frame % 64);
    [e setRenderPipelineState:_pipeline];
    [e setFragmentBytes:&phase length:sizeof(phase) atIndex:0];
    [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
    [e endEncoding];

    const CFTimeInterval now = CACurrentMediaTime(), dt = 1.0 / rate;
    if (!_anchorFrame || _rate != rate || pair.currentColor.frame < _anchorFrame) {
        _anchorFrame = pair.currentColor.frame;
        _anchorTime = now + 1.25 * dt;
        _rate = rate;
        _last = 0;
    }
    // A controlled test clock on the real display clock. One frame plus a
    // quarter-frame of playout lead fits the three-drawable pipeline: the
    // previous midpoint is due before the next producer, leaving two slots
    // for the new pair. Do not slide the clock on late frames or mask misses.
    const double correction = atomic_load_explicit(&_phaseCorrection, memory_order_relaxed);
    *realTarget = fma((double)(pair.currentColor.frame - _anchorFrame), dt,
                      _anchorTime + (isfinite(correction) ? correction : 0));
    const BOOL continuous = _last && pair.previousColor.frame == _last;
    _last = pair.currentColor.frame;
    if (!continuous) return nil;
    FXFGTextureStamp depth = pair.currentColor, motion = pair.currentColor;
    depth.allocation = 3; motion.allocation = 4;
    FXFGOffscreenScene *scene = [FXFGOffscreenScene new];
    scene.fixture = YES;
    scene.depth = _depth; scene.motion = _motion;
    scene.route = FXFGInputCalibratedExternal; // synthetic, not verified game motion
    scene.interval = (FXFGSceneInterval){
        .previousColor=pair.previousColor, .currentColor=pair.currentColor, .depth=depth, .motion=motion,
        .orderedQueue=(uint64_t)(uintptr_t)(__bridge void *)buffer.commandQueue,
        .previousPresentation=*realTarget-dt, .currentPresentation=*realTarget, .readyAt=CACurrentMediaTime(), .sampleDelta=(float)dt,
        .nearPlane=.1f,.farPlane=100,.verticalFOV=60,.aspectRatio=16.f/9.f,.motionScaleX=1,.motionScaleY=1,
        .orderedTextureAccess=true,.normalizedDepth=true,.motionCurrentToPrevious=true
    };
    scene.binding = (FXFGInputBinding){
        .images={.viewport={0,0,1920,1080},.verifiedDepthAndProjection=true,.verifiedViewport=true,
                 .continuousScene=true,.motionJitterCompatible=true,.hudSafePair=true},
        .projectionColor=pair.currentColor,.motionHistory=pair.previousColor,
        .colorPass=pair.currentColor.frame,.depthPass=pair.currentColor.frame,
        .projectionPass=pair.currentColor.frame,.motionPass=pair.currentColor.frame,
        .configuration=rate,.motionCalibrationVerified=true
    };
    return scene;
}
- (CFTimeInterval)timingAdvance {
    // Leave more of the measured refresh period for the compositor once
    // the display phase is known.
    return isfinite(atomic_load_explicit(&_phaseCorrection, memory_order_relaxed))
        ? fixtureRefreshPeriod / 4 : 0;
}

- (void)observeRealPresentedAt:(CFTimeInterval)presented requestedAt:(CFTimeInterval)requested {
    // The controlled oracle runs on the verified 120 Hz screen. Align the
    // request to the actual scanout phase once during warmup. Request inside
    // the target refresh period to avoid landing on a compositor boundary.
    if (!isfinite(presented) || !isfinite(requested) || requested <= 0 ||
        fabs(presented - requested) > 2 * fixtureRefreshPeriod) return;
    double expected = atomic_load_explicit(&_phaseCorrection, memory_order_relaxed);
    if (isfinite(expected)) return;
    const double correction = remainder(presented - requested - fixtureRefreshPeriod / 4, fixtureRefreshPeriod);
    if (atomic_compare_exchange_strong_explicit(&_phaseCorrection, &expected, correction,
                                                memory_order_relaxed, memory_order_relaxed))
        fprintf(stderr, "FXFG_FIXTURE_CLOCK calibrated phase_ms=%.3f\n", correction * 1000);
}
@end
