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
 "    float center = 700.0 + index * 16.0;\n"
 "    bool object = abs(q.x - center) < 120 && abs(q.y - 540.0) < 160;\n"
 "    bool grid = ((p.x / 32 + p.y / 32) & 1) == 1;\n"
 "    color.write(object ? half4(grid ? 0.95 : 0.72,0.12,0.05,1) : half4(grid ? 0.2 : 0.28,0.3,0.4,1), p);\n"
 "    float z = object ? 2.0 : 8.0;\n"
 "    depth.write(float4(100.0 / 99.9 - 10.0 / (99.9 * z)), p);\n"
 "    motion.write(half4(object ? -16.0 : 0.0,0,0,0), p);\n"
 "}\n";

static id<MTLTexture> texture(id<MTLDevice> device, MTLPixelFormat format, MTLStorageMode storage) {
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format
                                                                                   width:width height:height
                                                                               mipmapped:NO];
    desc.storageMode = storage;
    desc.usage = MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite | MTLTextureUsageRenderTarget;
    return [device newTextureWithDescriptor:desc];
}

int main(int argc, char **argv) {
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
