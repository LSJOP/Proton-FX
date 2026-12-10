#import "FXFGDepthSnapshot.h"

static BOOL inFrame(FXFGTextureStamp a,FXFGTextureStamp b) {
    return a.frame && a.frame==b.frame && a.stream.context && a.stream.swapchain &&
           a.stream.layer && a.stream.generation && a.stream.context==b.stream.context &&
           a.stream.swapchain==b.stream.swapchain && a.stream.layer==b.stream.layer &&
           a.stream.generation==b.stream.generation && a.allocation && b.allocation &&
           a.allocation != b.allocation;
}

BOOL fxfg_encode_depth_snapshot(id<MTLCommandBuffer> cb,id<MTLComputePipelineState> pipeline,
    id<MTLTexture> depth,id<MTLTexture> destination,FXFGDepthSnapshotEvidence e) {
    id<MTLDevice> device=cb.device;
    if (!device || cb.status!=MTLCommandBufferStatusNotEnqueued || pipeline.device!=device ||
        pipeline.maxTotalThreadsPerThreadgroup<64 || depth.device!=device || destination.device!=device ||
        !inFrame(e.renderDepth,e.currentColor) || !e.singleSampleStored || !e.verifiedProjection ||
        !e.storePass || !e.projectionPass || depth.framebufferOnly || destination.framebufferOnly ||
        depth.textureType!=MTLTextureType2D || destination.textureType!=MTLTextureType2D ||
        depth.sampleCount!=1 || destination.sampleCount!=1 || depth==destination ||
        destination.parentTexture || destination.storageMode!=MTLStorageModePrivate ||
        depth.storageMode==MTLStorageModeMemoryless ||
        depth.hazardTrackingMode==MTLHazardTrackingModeUntracked ||
        destination.hazardTrackingMode==MTLHazardTrackingModeUntracked ||
        !(depth.usage&MTLTextureUsageShaderRead) ||
        (destination.usage&(MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite)) !=
            (MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite) ||
        (depth.pixelFormat!=MTLPixelFormatDepth32Float && depth.pixelFormat!=MTLPixelFormatDepth32Float_Stencil8) ||
        destination.pixelFormat!=MTLPixelFormatR32Float || depth.width!=destination.width ||
        depth.height!=destination.height || depth.width!=e.renderDepth.width ||
        depth.height!=e.renderDepth.height)
        return NO;
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    if(!enc) return NO;
    [enc setComputePipelineState:pipeline];
    [enc setTexture:depth atIndex:0];
    [enc setTexture:destination atIndex:1];
    [enc dispatchThreadgroups:MTLSizeMake((depth.width+7)/8,(depth.height+7)/8,1)
            threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [enc endEncoding];
    return YES;
}
