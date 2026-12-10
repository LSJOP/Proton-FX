#import <Foundation/Foundation.h>
#import "../fxfg/FXFGDepthSnapshot.h"
#include <math.h>
#include <stdio.h>

static id<MTLTexture> texture(id<MTLDevice> device,MTLPixelFormat format,MTLTextureUsage usage,BOOL shared) {
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:147 height:79 mipmapped:NO];
    d.usage=usage;d.storageMode=shared?MTLStorageModeShared:MTLStorageModePrivate;
    return [device newTextureWithDescriptor:d];
}

int main(int argc,char **argv) {
    @autoreleasepool {
        if(argc!=2) return 2;
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> q=[device newCommandQueue];
        NSError *error=nil;
        id<MTLLibrary> library=[device newLibraryWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]] error:&error];
        id<MTLFunction> f=[library newFunctionWithName:@"fxfg_snapshot_depth32"];
        if(!q||!f) return 2;
        id<MTLComputePipelineState> p=[device newComputePipelineStateWithFunction:f error:&error];
        if(!p) return 2;
        const MTLPixelFormat formats[]={MTLPixelFormatDepth32Float,MTLPixelFormatDepth32Float_Stencil8};
        const FXFGStream stream={1,2,3,4};
        FXFGDepthSnapshotEvidence e={.renderDepth={stream,9,21,147,79},
            .currentColor={stream,9,22,1920,1080},.storePass=20,.projectionPass=19,
            .singleSampleStored=true,.verifiedProjection=true};
        for (NSUInteger n=0;n<sizeof(formats)/sizeof(formats[0]);n++) {
            id<MTLTexture> depth=texture(device,formats[n],MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget,NO);
            id<MTLTexture> out=texture(device,MTLPixelFormatR32Float,MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite,NO);
            id<MTLTexture> witness=texture(device,MTLPixelFormatR32Float,MTLTextureUsageShaderRead,YES);
            if(!depth||!out||!witness) return 3;
            const double clear=n?.73:.24;
            id<MTLCommandBuffer> b=[q commandBuffer];
            MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
            pass.depthAttachment.texture=depth;pass.depthAttachment.loadAction=MTLLoadActionClear;
            pass.depthAttachment.storeAction=MTLStoreActionStore;pass.depthAttachment.clearDepth=clear;
            id<MTLRenderCommandEncoder> r=[b renderCommandEncoderWithDescriptor:pass];
            if(!r) return 3;
            [r endEncoding];
            FXFGDepthSnapshotEvidence invalid=e;invalid.currentColor.frame--;
            if(fxfg_encode_depth_snapshot(b,p,depth,out,invalid) ||
               !fxfg_encode_depth_snapshot(b,p,depth,out,e)) return 4;
            id<MTLBlitCommandEncoder> blit=[b blitCommandEncoder];
            if(!blit) return 4;
            [blit copyFromTexture:out toTexture:witness];[blit endEncoding];
            [b commit];[b waitUntilCompleted]; // standalone synthetic diagnostic only
            if(b.status!=MTLCommandBufferStatusCompleted) return 5;
            float sample=0;
            [witness getBytes:&sample bytesPerRow:sizeof(sample) fromRegion:MTLRegionMake2D(146,78,1,1) mipmapLevel:0];
            printf("Depth snapshot format %lu edge sample %.6f\\n",formats[n],sample);
            if(!isfinite(sample)||fabs((double)sample-clear)>1e-5) return 6;
        }
        return 0;
    }
}
