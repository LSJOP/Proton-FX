#import <Foundation/Foundation.h>
#import <Metal/Metal.h>

// Targeted checks for the new image policy only. No VT or window fixture.
int main(int argc,const char **argv) {
    @autoreleasepool {
        if(argc!=2) return 2;
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> queue=[device newCommandQueue];
        id<MTLLibrary> lib=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:NULL];
        id<MTLComputePipelineState> compare=[device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_image_compare"] error:NULL];
        MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:4 height:4 mipmapped:NO];
        d.storageMode=MTLStorageModeShared; d.usage=MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget;
        id<MTLTexture> previous=[device newTextureWithDescriptor:d], current=[device newTextureWithDescriptor:d];
        id<MTLTexture> generated=[device newTextureWithDescriptor:d], output=[device newTextureWithDescriptor:d];
        d.pixelFormat=MTLPixelFormatRG32Float;
        id<MTLTexture> motion=[device newTextureWithDescriptor:d];
        MTLRenderPipelineDescriptor *p=[MTLRenderPipelineDescriptor new];
        p.vertexFunction=[lib newFunctionWithName:@"fxfg_image_vs"];
        p.fragmentFunction=[lib newFunctionWithName:(getenv("PROTON_FX_BETA10") && !strcmp(getenv("PROTON_FX_BETA10"),"quality1121")) ? @"fxfg_image_quality" : @"fxfg_image_protect_motion"];
        p.colorAttachments[0].pixelFormat=output.pixelFormat;
        id<MTLRenderPipelineState> protect=[device newRenderPipelineStateWithDescriptor:p error:NULL];
        id<MTLBuffer> changes=[device newBufferWithLength:4 options:MTLResourceStorageModeShared];
        if(!compare||!protect||!previous||!current||!generated||!output||!changes) return 3;
        uint8_t black[64]={0},white[64],red[64];
        memset(white,255,sizeof white);
        for(int i=0;i<16;++i){red[4*i]=255;red[4*i+1]=red[4*i+2]=0;red[4*i+3]=255;}
        [previous replaceRegion:MTLRegionMake2D(0,0,4,4) mipmapLevel:0 withBytes:black bytesPerRow:16];
        [generated replaceRegion:MTLRegionMake2D(0,0,4,4) mipmapLevel:0 withBytes:red bytesPerRow:16];
        for(unsigned cut=0;cut<4;++cut) {
            float vectors[32]={0};
            // A bad vector adjacent to (1,1) should not suppress the far corner.
            if(cut==2) vectors[2*(4+3)]=12;
            if(cut==3) vectors[2*(4+1)]=-3;
            [motion replaceRegion:MTLRegionMake2D(0,0,4,4) mipmapLevel:0 withBytes:vectors bytesPerRow:32];
            [current replaceRegion:MTLRegionMake2D(0,0,4,4) mipmapLevel:0 withBytes:cut ? white : black bytesPerRow:16];
            *(uint32_t *)changes.contents=0;
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLComputeCommandEncoder> ce=[cb computeCommandEncoder];
            [ce setComputePipelineState:compare];
            [ce setTexture:previous atIndex:0];[ce setTexture:current atIndex:1];[ce setBuffer:changes offset:0 atIndex:0];
            [ce dispatchThreadgroups:MTLSizeMake(8,8,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];[ce endEncoding];
            MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
            pass.colorAttachments[0].texture=output;
            pass.colorAttachments[0].loadAction=MTLLoadActionDontCare;pass.colorAttachments[0].storeAction=MTLStoreActionStore;
            id<MTLRenderCommandEncoder> e=[cb renderCommandEncoderWithDescriptor:pass];
            [e setRenderPipelineState:protect];[e setFragmentTexture:previous atIndex:0];[e setFragmentTexture:current atIndex:1];[e setFragmentTexture:generated atIndex:2];[e setFragmentTexture:motion atIndex:3];
            [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];[e endEncoding];[cb commit];[cb waitUntilCompleted];
            if(cb.status!=MTLCommandBufferStatusCompleted||*(uint32_t *)changes.contents!=(cut ? 4096u : 0u)) return 4;
            uint8_t pixel[4];[output getBytes:pixel bytesPerRow:4 fromRegion:MTLRegionMake2D(1,1,1,1) mipmapLevel:0];
            // Static pixels take current black. Changing pixels retain generated red.
            if(pixel[0]!=(cut ? 255 : 0)||pixel[1]!=(cut>=2 ? 255 : 0)||pixel[2]!=pixel[1]) return 5;
            [output getBytes:pixel bytesPerRow:4 fromRegion:MTLRegionMake2D(0,0,1,1) mipmapLevel:0];
            if(pixel[0]!=(cut ? 255 : 0)||pixel[1]||pixel[2]) return 6;
        }
        puts("image policy: static protection, local motion boundary, disocclusion, unaffected region and hard cut passed");
    }
    return 0;
}
