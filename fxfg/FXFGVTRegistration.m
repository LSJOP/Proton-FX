#import "FXFGVTRegistration.h"
#import <QuartzCore/QuartzCore.h>

static BOOL textureOK(id<MTLTexture> t,id<MTLDevice> device) {
    return t && t.device==device && t.textureType==MTLTextureType2D && t.sampleCount==1 &&
        !t.framebufferOnly && t.storageMode!=MTLStorageModeMemoryless &&
        t.hazardTrackingMode!=MTLHazardTrackingModeUntracked && t.width && t.height &&
        t.width<=8192 && t.height<=8192;
}

BOOL fxfg_encode_registered_vt(id<MTLCommandBuffer> cb,id<MTLComputePipelineState> pipeline,
 FXFGVTField *field,FXFGVTGridCalibration calibration,FXFGColorViewport viewport,
 FXFGTextureStamp depthStamp,id<MTLTexture> depth,id<MTLTexture> output) {
    id<MTLDevice> device=cb.device;
    id<MTLTexture> coarse=field.grid;
    const FXFGTextureStamp color=field.currentColor;
    if (!device || !field || field.deadline<=CACurrentMediaTime() ||
        cb.status!=MTLCommandBufferStatusNotEnqueued || pipeline.device!=device ||
        pipeline.maxTotalThreadsPerThreadgroup<64 || !textureOK(coarse,device) ||
        !textureOK(depth,device) || !textureOK(output,device) ||
        coarse==depth || coarse==output || depth==output || output.parentTexture ||
        !(coarse.usage&MTLTextureUsageShaderRead) || !(depth.usage&MTLTextureUsageShaderRead) ||
        (coarse.pixelFormat!=MTLPixelFormatRG16Float && coarse.pixelFormat!=MTLPixelFormatRG32Float) ||
        output.storageMode!=MTLStorageModePrivate ||
        output.pixelFormat!=MTLPixelFormatRG16Float || depth.pixelFormat!=MTLPixelFormatR32Float ||
        !(output.usage&MTLTextureUsageShaderRead) || !(output.usage&MTLTextureUsageShaderWrite) ||
        output.width!=depth.width || output.height!=depth.height ||
        depth.width!=depthStamp.width || depth.height!=depthStamp.height ||
        !depthStamp.allocation || depthStamp.allocation==color.allocation ||
        depthStamp.allocation==field.previousColor.allocation ||
        depthStamp.frame!=color.frame || depthStamp.stream.context!=color.stream.context ||
        depthStamp.stream.swapchain!=color.stream.swapchain || depthStamp.stream.layer!=color.stream.layer ||
        depthStamp.stream.generation!=color.stream.generation)
        return NO;
    FXFGVTGridPlan plan;
    if (!fxfg_vt_grid_plan(calibration,viewport,color.width,color.height,
        (uint32_t)coarse.width,(uint32_t)coarse.height,(uint32_t)depth.width,(uint32_t)depth.height,&plan))
        return NO;
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    if(!enc) return NO;
    [enc setComputePipelineState:pipeline];
    [enc setTexture:coarse atIndex:0];
    [enc setTexture:depth atIndex:1];
    [enc setTexture:output atIndex:2];
    [enc setBytes:&plan.viewport length:sizeof(plan.viewport) atIndex:0];
    [enc setBytes:plan.geometry length:sizeof(plan.geometry) atIndex:1];
    [enc setBytes:plan.vectorScale length:sizeof(plan.vectorScale) atIndex:2];
    [enc dispatchThreadgroups:MTLSizeMake((output.width+7)/8,(output.height+7)/8,1)
        threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [enc endEncoding];
    // The CVPixelBuffer and CVMetalTexture wrapper stay live until actual GPU use ends.
    [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {(void)done;(void)field;}];
    return YES;
}
