#import <Foundation/Foundation.h>
#import "../fxfg/FXFGOpticalFlow.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static int W = 1472, H = 960, DW = 736, DH = 480;
static id<MTLTexture> tex(id<MTLDevice> dev, NSUInteger w, NSUInteger h, MTLPixelFormat f) {
    MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:f width:w height:h mipmapped:NO];
    d.storageMode = MTLStorageModeShared;
    d.usage = MTLTextureUsageShaderRead;
    return [dev newTextureWithDescriptor:d];
}
static uint8_t lum(int x, int y) {
    float f = 116.f + 29.f * sinf((float)x*.171f) + 29.f * sinf((float)y*.099f)
                   + 27.f * sinf((float)(x+y)*.293f)
                   + 28.f * cosf((float)x*.127f - (float)y*.271f);
    return (uint8_t)f;
}
static void scene(id<MTLTexture> t, uint8_t *pixels, int dx, int dy) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        size_t i = ((size_t)y*W+(size_t)x)*4;
        uint8_t y8 = lum(x-dx, y-dy);
        if (t.pixelFormat == MTLPixelFormatRGB10A2Unorm) {
            uint32_t c = ((uint32_t)y8 * 1023u + 127u) / 255u;
            uint32_t pixel = c | (c << 10) | (c << 20) | (3u << 30);
            memcpy(pixels + i, &pixel, sizeof(pixel));
        } else {
            pixels[i] = pixels[i+1] = pixels[i+2] = y8;
            pixels[i+3] = 255;
        }
    }
    [t replaceRegion:MTLRegionMake2D(0,0,W,H) mipmapLevel:0 withBytes:pixels bytesPerRow:W*4];
}
static float half_value(uint16_t raw) {
    const int sign = (raw & 0x8000) ? -1 : 1;
    const unsigned e = (raw >> 10) & 31, m = raw & 1023;
    if (e == 31) return NAN;
    return (float)sign * (e ? ldexpf(1.f + (float)m/1024.f, (int)e-15) : ldexpf((float)m, -24));
}
int main(int argc, char **argv) {
    @autoreleasepool {
        CHECK(argc == 2 || (argc == 3 && strcmp(argv[2], "--1080p") == 0));
        if (argc == 3) { W = 1920; H = 1080; DW = 1600; DH = 900; }
        id<MTLDevice> d = MTLCreateSystemDefaultDevice();
        CHECK(d);
        NSError *error = nil;
        NSURL *url = [NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]];
        id<MTLLibrary> lib = [d newLibraryWithURL:url error:&error];
        if (!lib) fprintf(stderr, "%s\n", error.localizedDescription.UTF8String);
        CHECK(lib);
        id<MTLCommandQueue> q = [d newCommandQueue];
        FXFGOpticalFlow *flow = [[FXFGOpticalFlow alloc] initWithLibrary:lib queue:q
            colorSize:MTLSizeMake(W,H,1) depthSize:MTLSizeMake(DW,DH,1) error:&error];
        CHECK(flow);
        MTLPixelFormat color = argc == 3 ? MTLPixelFormatRGB10A2Unorm : MTLPixelFormatBGRA8Unorm;
        id<MTLTexture> previous = tex(d,W,H,color);
        id<MTLTexture> current = tex(d,W,H,color);
        id<MTLTexture> depth = tex(d,DW,DH,MTLPixelFormatR32Float);
        id<MTLTexture> witness = tex(d,DW,DH,MTLPixelFormatRG16Float);
        CHECK(previous && current && depth && witness);
        uint8_t *colorBytes = malloc(W*H*4);
        float *depthBytes = malloc(DW*DH*sizeof(float));
        uint16_t *vectors = malloc(DW*DH*2*sizeof(uint16_t));
        CHECK(colorBytes && depthBytes && vectors);
        scene(previous,colorBytes,0,0);
        for (int i=0; i<DW*DH; ++i) depthBytes[i] = i%DW < DW/2 ? .3f : .8f;
        [depth replaceRegion:MTLRegionMake2D(0,0,DW,DH) mipmapLevel:0 withBytes:depthBytes bytesPerRow:DW*4];
        const int offsets[][2] = {{0,0},{24,-8},{64,-16}};
        const FXFGColorViewport viewport = {0,0,W,H};
        const FXFGColorViewport invalidViewport = {0,0,W+1,H};
        for (unsigned i=0; i<sizeof(offsets)/sizeof(offsets[0]); ++i) {
            scene(current,colorBytes,offsets[i][0],offsets[i][1]);
            id<MTLCommandBuffer> b = [q commandBuffer];
            CHECK(![flow encodeMotionOn:b previous:current current:current depth:depth viewport:viewport]);
            CHECK(![flow encodeMotionOn:b previous:previous current:current depth:depth viewport:invalidViewport]);
            id<MTLTexture> m = [flow encodeMotionOn:b previous:previous current:current depth:depth viewport:viewport];
            CHECK(m && m.storageMode == MTLStorageModePrivate && m.width == (NSUInteger)DW && m.height == (NSUInteger)DH);
            id<MTLBlitCommandEncoder> blit = [b blitCommandEncoder];
            [blit copyFromTexture:m toTexture:witness];
            [blit endEncoding];
            [b commit]; [b waitUntilCompleted]; // standalone witness only
            if (b.error) fprintf(stderr,"%s\n",b.error.localizedDescription.UTF8String);
            CHECK(b.status == MTLCommandBufferStatusCompleted);
            [witness getBytes:vectors bytesPerRow:DW*4 fromRegion:MTLRegionMake2D(0,0,DW,DH) mipmapLevel:0];
            double epe=0; unsigned count=0;
            for(int y=40;y<DH-40;y+=7) for(int x=56;x<DW-56;x+=7) {
                const unsigned at=((unsigned)y*DW+(unsigned)x)*2;
                const float vx=half_value(vectors[at]), vy=half_value(vectors[at+1]);
                CHECK(isfinite(vx) && isfinite(vy));
                epe+=hypotf(vx+(float)offsets[i][0]*(float)DW/(float)W,
                            vy+(float)offsets[i][1]*(float)DH/(float)H);
                ++count;
            }
            printf("translation (%d,%d), depth-grid mean endpoint error %.3f px\n", offsets[i][0],offsets[i][1],epe/count);
            CHECK(epe/count < (i == 2 ? 6.0 : 3.0));
        }
        free(vectors); free(depthBytes); free(colorBytes);
    }
    return 0;
}
