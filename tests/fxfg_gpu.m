#import <Cocoa/Cocoa.h>
#import "../fxfg/FXFGPresenter.h"
#import "../fxfg/FXFGInterpolator.h"
#import <MetalFX/MetalFX.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "Failed at line %d: %s\n", __LINE__, #condition); return 1; \
} } while (0)

enum { width = 1920, height = 1080 };
static const float frameTime = 1.0f / 60.0f;
static NSString *const sceneShader =
@"#include <metal_stdlib>\n"
 "using namespace metal;\n"
 "kernel void scene(texture2d<half,access::write> color [[texture(0)]],\n"
 "                  texture2d<float,access::write> depth [[texture(1)]],\n"
 "                  texture2d<half,access::write> motion [[texture(2)]],\n"
 "                  constant uint &index [[buffer(0)]], uint2 p [[thread_position_in_grid]]) {\n"
 "    float2 q = float2(p) + 0.5;\n"
 "    uint phase = index % 64;\n"
 "    float center = 700.0 + min(phase, 64 - phase) * 16.0;\n"
 "    bool object = abs(q.x - center) < 120 && abs(q.y - 540.0) < 160;\n"
 "    bool grid = ((p.x / 32 + p.y / 32) & 1) == 1;\n"
 "    color.write(object ? half4(grid ? 0.95 : 0.72,0.12,0.05,1) : half4(grid ? 0.2 : 0.28,0.3,0.4,1), p);\n"
 "    float z = object ? 2.0 : 8.0;\n"
 "    depth.write(float4(100.0 / 99.9 - 10.0 / (99.9 * z)), p);\n"
 "    float dx = phase > 0 && phase <= 32 ? -16.0 : 16.0;\n"
 "    motion.write(half4(object ? dx : 0.0,0,0,0), p);\n"
 "}\n";

static id<MTLTexture> texture(id<MTLDevice> device, MTLPixelFormat format, MTLStorageMode storage) {
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format
                                                                                   width:width height:height
                                                                               mipmapped:NO];
    desc.storageMode = storage;
    desc.usage = MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite | MTLTextureUsageRenderTarget;
    return [device newTextureWithDescriptor:desc];
}

static int verifyPresentation(unsigned sourceFPS) {
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    CHECK(device && [MTLFXFrameInterpolatorDescriptor supportsDevice:device]);
    NSRect bounds = NSMakeRect(0, 0, 960, 540);
    NSWindow *window = [[NSWindow alloc] initWithContentRect:bounds styleMask:NSWindowStyleMaskTitled
                                                   backing:NSBackingStoreBuffered defer:NO];
    window.title = @"FXFG MetalFX presentation fixture";
    CAMetalLayer *layer = [CAMetalLayer layer];
    layer.device = device;
    layer.pixelFormat = MTLPixelFormatRGBA16Float;
    layer.framebufferOnly = NO;
    layer.maximumDrawableCount = 3;
    window.contentView.layer = layer;
    window.contentView.wantsLayer = YES;
    layer.drawableSize = CGSizeMake(width, height);
    [window center];
    [window makeKeyAndOrderFront:nil];
    [NSApp activate];

    id<MTLLibrary> library = [device newLibraryWithSource:sceneShader options:nil error:nil];
    id<MTLComputePipelineState> pipeline =
        [device newComputePipelineStateWithFunction:[library newFunctionWithName:@"scene"] error:nil];
    id<MTLCommandQueue> queue = [device newCommandQueue];
    FXFGPresenter *presenter = [[FXFGPresenter alloc] initWithLayer:layer];
    id<MTLTexture> first = texture(device, layer.pixelFormat, MTLStorageModePrivate);
    id<MTLTexture> second = texture(device, layer.pixelFormat, MTLStorageModePrivate);
    id<MTLTexture> depth = texture(device, MTLPixelFormatR32Float, MTLStorageModePrivate);
    id<MTLTexture> motion = texture(device, MTLPixelFormatRG16Float, MTLStorageModePrivate);
    FXFGInterpolator *fx = [[FXFGInterpolator alloc] initWithColor:first depth:depth motion:motion];
    CHECK(presenter && pipeline && queue && first && second && depth && motion && fx);
    FXFGCamera camera = {
        .nearPlane = .1f, .farPlane = 100, .verticalFOV = 60, .aspectRatio = (float)width / height,
        .motionVectorScale = {1, 1}
    };
    NSMutableArray<NSArray<NSNumber *> *> *events = [NSMutableArray array];
    id<MTLTexture> previous = second, current = first;
    const double interval = 1.0 / sourceFPS;
    double start = CACurrentMediaTime() + .2;
    for (uint32_t n = 0; n < 4 * sourceFPS; n++) {
        @autoreleasepool {
            while (CACurrentMediaTime() < start + n * interval)
                [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.001]];
            id<MTLCommandBuffer> buffer = [queue commandBuffer];
            id<MTLComputeCommandEncoder> compute = [buffer computeCommandEncoder];
            uint32_t phase = n;
            [compute setComputePipelineState:pipeline];
            [compute setTexture:current atIndex:0];
            [compute setTexture:depth atIndex:1];
            [compute setTexture:motion atIndex:2];
            [compute setBytes:&phase length:sizeof(phase) atIndex:0];
            [compute dispatchThreads:MTLSizeMake(width, height, 1) threadsPerThreadgroup:MTLSizeMake(16, 8, 1)];
            [compute endEncoding];
            id<MTLTexture> generated = n == 0 ? nil :
                [fx encodeOn:buffer previousColor:previous currentColor:current depth:depth motion:motion
                       camera:camera deltaTime:interval resetHistory:n == 1];
            dispatch_semaphore_t done = dispatch_semaphore_create(0);
            __block BOOL rendered = NO;
            CHECK(([presenter offerReal:current generated:generated after:buffer frameInterval:interval
                              feedback:^(BOOL gen, CFTimeInterval time) {
                @synchronized(events) { [events addObject:@[@(n), @(gen), @(time)]]; }
            } completion:^(BOOL ok) {
                rendered = ok;
                dispatch_semaphore_signal(done);
            }]));
            [buffer commit];
            double timeout = CACurrentMediaTime() + 2;
            while (dispatch_semaphore_wait(done, DISPATCH_TIME_NOW)) {
                CHECK(CACurrentMediaTime() < timeout);
                [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.001]];
            }
            CHECK(rendered);
            previous = current;
            current = current == first ? second : first;
        }
    }
    [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.5]];
    NSArray *snapshot;
    @synchronized(events) { snapshot = [events copy]; }
    NSUInteger realCount = 0, generatedCount = 0, unordered = 0, zero = 0;
    double firstTime = 0, lastTime = 0;
    NSMutableDictionary *realTimes = [NSMutableDictionary dictionary];
    for (NSArray<NSNumber *> *event in snapshot) {
        if (!event[2].doubleValue) zero++;
        else if (!event[1].boolValue) realTimes[event[0]] = event[2];
    }
    for (NSArray<NSNumber *> *event in snapshot) {
        NSUInteger n = event[0].unsignedIntegerValue;
        double t = event[2].doubleValue;
        if (n < sourceFPS || n >= 3 * sourceFPS || t <= 0) continue;
        if (!firstTime || t < firstTime) firstTime = t;
        if (t > lastTime) lastTime = t;
        printf("drawable frame=%lu generated=%d presentedTime=%.9f\n", n, event[1].boolValue, t);
        if (event[1].boolValue) {
            generatedCount++;
            double a = [realTimes[@(n - 1)] doubleValue], b = [realTimes[@(n)] doubleValue];
            if (!(a > 0 && a < t && t < b)) unordered++;
        } else realCount++;
    }
    double elapsed = lastTime - firstTime;
    CHECK(elapsed > 0);
    printf("real_fps=%.2f generated_fps=%.2f total_fps=%.2f unordered=%lu zero=%lu\n",
           realCount / elapsed, generatedCount / elapsed, (realCount + generatedCount) / elapsed,
           unordered, zero);
    [window orderOut:nil];
    CHECK(realCount >= sourceFPS && generatedCount >= sourceFPS && unordered == 0);
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "--present-30") == 0) return verifyPresentation(30);
    if (argc == 2 && strcmp(argv[1], "--present-60") == 0) return verifyPresentation(60);
    const BOOL bound = argc == 2 && strcmp(argv[1], "--bound") == 0;
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        CHECK(device && [MTLFXFrameInterpolatorDescriptor supportsDevice:device]);
        printf("device=%s MetalFX=true Metal4FX=%d extent=%dx%d\n", device.name.UTF8String,
               [MTLFXFrameInterpolatorDescriptor supportsMetal4FX:device], width, height);
        NSError *error = nil;
        id<MTLLibrary> library = [device newLibraryWithSource:sceneShader options:nil error:&error];
        if (!library) fprintf(stderr, "%s\n", error.localizedDescription.UTF8String);
        CHECK(library);
        id<MTLComputePipelineState> pipeline =
            [device newComputePipelineStateWithFunction:[library newFunctionWithName:@"scene"] error:&error];
        CHECK(pipeline);
        id<MTLCommandQueue> queue = [device newCommandQueue];
        id<MTLTexture> first = texture(device, MTLPixelFormatRGBA16Float, MTLStorageModePrivate);
        id<MTLTexture> second = texture(device, MTLPixelFormatRGBA16Float, MTLStorageModePrivate);
        id<MTLTexture> depth = texture(device, MTLPixelFormatR32Float, MTLStorageModePrivate);
        id<MTLTexture> motion = texture(device, MTLPixelFormatRG16Float, MTLStorageModePrivate);
        id<MTLTexture> witness = texture(device, MTLPixelFormatRGBA16Float, MTLStorageModeShared);
        CHECK(queue && first && second && depth && motion && witness);

        FXFGInterpolator *interpolator = [[FXFGInterpolator alloc] initWithColor:first depth:depth motion:motion];
        CHECK(interpolator);
        FXFGCamera camera = {
            .nearPlane = 0.1f, .farPlane = 100.f, .verticalFOV = 60.f, .aspectRatio = (float)width / height,
            .motionVectorScale = {1.f, 1.f},
        };
        id<MTLTexture> previous = second, current = first;
        for (uint32_t index = 0; index < 12; ++index) {
            id<MTLCommandBuffer> buffer = [queue commandBuffer];
            id<MTLComputeCommandEncoder> compute = [buffer computeCommandEncoder];
            [compute setComputePipelineState:pipeline];
            [compute setTexture:current atIndex:0];
            [compute setTexture:depth atIndex:1];
            [compute setTexture:motion atIndex:2];
            [compute setBytes:&index length:sizeof(index) atIndex:0];
            [compute dispatchThreads:MTLSizeMake(width, height, 1) threadsPerThreadgroup:MTLSizeMake(16, 8, 1)];
            [compute endEncoding];
            if (index == 11 && !bound) {
                // Rejected metadata must leave the next eligible submission in history-seeding mode.
                FXFGCamera invalid = camera;
                invalid.verticalFOV = NAN;
                CHECK(![interpolator encodeOn:buffer previousColor:previous currentColor:current
                                        depth:depth motion:motion camera:invalid deltaTime:frameTime
                                 resetHistory:NO]);
            }
            // The first image establishes an actual previous texture for the next buffer.
            if (index != 0) {
                id<MTLTexture> generated;
                if (bound) {
                    // Synthetic source identities are confined to this standalone fixture.
                    const FXFGStream stream = {1, 2, 3, 1};
                    const uint64_t previousAllocation = previous == first ? 1 : 2;
                    const uint64_t currentAllocation = current == first ? 1 : 2;
                    const double previousAt = 1 + index * (double)frameTime;
                    const FXFGSceneInterval interval = {
                        .previousColor = {stream, index, previousAllocation, width, height},
                        .currentColor = {stream, index + 1, currentAllocation, width, height},
                        .depth = {stream, index + 1, 3, width, height},
                        .motion = {stream, index + 1, 4, width, height},
                        .orderedQueue = 1, .previousPresentation = previousAt,
                        .currentPresentation = previousAt + frameTime, .readyAt = previousAt,
                        .nearPlane = camera.nearPlane, .farPlane = camera.farPlane,
                        .verticalFOV = index == 11 ? NAN : camera.verticalFOV, .aspectRatio = camera.aspectRatio,
                        .motionScaleX = 1, .motionScaleY = 1, .engineInputs = true,
                        .orderedTextureAccess = true, .normalizedDepth = true, .motionCurrentToPrevious = true,
                    };
                    FXFGFrameDecision decision;
                    generated = [interpolator encodeBoundOn:buffer previousColor:previous currentColor:current
                                                      depth:depth motion:motion interval:&interval decision:&decision];
                    CHECK(decision.disposition == (index == 1 ? FXFGSeedHistory :
                                                    index == 11 ? FXFGStockInvalidMetadata : FXFGInterpolate));
                    if (generated) CHECK(decision.generatedAt > previousAt && decision.generatedAt < decision.realAt);
                } else {
                    generated = [interpolator encodeOn:buffer previousColor:previous
                                          currentColor:current depth:depth motion:motion
                                                camera:camera deltaTime:frameTime resetHistory:NO];
                }
                CHECK((generated != nil) == (index >= 2 && index < 11));
                if (generated) {
                    CHECK(generated.storageMode == MTLStorageModePrivate);
                    id<MTLBlitCommandEncoder> blit = [buffer blitCommandEncoder];
                    [blit copyFromTexture:generated toTexture:witness];
                    [blit endEncoding];
                }
            }
            [buffer commit];
            [buffer waitUntilCompleted];
            if (buffer.error) fprintf(stderr, "%s\n", buffer.error.localizedDescription.UTF8String);
            CHECK(buffer.status == MTLCommandBufferStatusCompleted);
            previous = current;
            current = (current == first ? second : first);
        }

        // Read back one row in the test only. Check the moving foreground's centroid, not just
        // completion or texture allocation, so an endpoint copy cannot satisfy the witness.
        _Float16 row[width * 4];
        [witness getBytes:row bytesPerRow:sizeof(row) fromRegion:MTLRegionMake2D(0, height / 2, width, 1)
              mipmapLevel:0];
        double xSum = 0;
        unsigned red = 0;
        for (NSUInteger x = 0; x < width; ++x) {
            if (row[4 * x] > 0.65f && row[4 * x + 1] < 0.19f) {
                xSum += x + 0.5;
                ++red;
            }
        }
        const double centroid = red ? xSum / red : -1;
        printf("MetalFX output=private GPU complete dark-red pixels=%u previousX=844 realX=860 generatedX=%.2f\n",
               red, centroid);
        CHECK(red > 180 && red < 270 && fabs(centroid - 852) < 4);
    }
}
