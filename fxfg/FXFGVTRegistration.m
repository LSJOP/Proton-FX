#import "FXFGVTRegistration.h"
#import <QuartzCore/QuartzCore.h>

static BOOL textureOK(id<MTLTexture> t,id<MTLDevice> device) {
    return t && t.device==device && t.textureType==MTLTextureType2D && t.sampleCount==1 &&
        !t.framebufferOnly && t.storageMode!=MTLStorageModeMemoryless &&
        t.hazardTrackingMode!=MTLHazardTrackingModeUntracked && t.width && t.height &&
        t.width<=8192 && t.height<=8192;
}

static BOOL registrationPlan(id<MTLCommandBuffer> cb,id<MTLComputePipelineState> pipeline,
 FXFGVTField *field,FXFGVTGridCalibration calibration,FXFGColorViewport viewport,
 FXFGTextureStamp depthStamp,id<MTLTexture> depth,id<MTLTexture> output,FXFGVTGridPlan *plan) {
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
    return fxfg_vt_grid_plan(calibration,viewport,color.width,color.height,
        (uint32_t)coarse.width,(uint32_t)coarse.height,(uint32_t)depth.width,(uint32_t)depth.height,plan);
}

BOOL fxfg_encode_flat_vt(id<MTLCommandBuffer> cb,id<MTLComputePipelineState> pipeline,
 FXFGVTField *field,FXFGVTGridCalibration c,FXFGColorViewport v,
 FXFGTextureStamp stamp,id<MTLTexture> depth,id<MTLTexture> output,
 id<MTLTexture> previous,id<MTLTexture> current) {
    FXFGVTGridPlan plan;
    if (!registrationPlan(cb,pipeline,field,c,v,stamp,depth,output,&plan) ||
        c.calibration!=1 || c.gridWidth!=120 || c.gridHeight!=68 ||
        c.colorWidth!=1920 || c.colorHeight!=1080 ||
        c.centerX!=8 || c.centerY!=8 || c.stepX!=16 || c.stepY!=16 ||
        v.x || v.y || v.width!=1920 || v.height!=1080 ||
        output.width!=1920 || output.height!=1080 ||
        !textureOK(previous,cb.device) || !textureOK(current,cb.device) ||
        previous==current || previous==output || current==output ||
        previous==field.grid || current==field.grid || previous.pixelFormat!=current.pixelFormat ||
        previous.width!=1920 || previous.height!=1080 || current.width!=1920 || current.height!=1080)
        return NO;
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    if (!enc) return NO;
    [enc setComputePipelineState:pipeline];
    [enc setTexture:previous atIndex:0]; [enc setTexture:current atIndex:1];
    [enc setTexture:field.grid atIndex:2]; [enc setTexture:output atIndex:3];
    [enc dispatchThreadgroups:MTLSizeMake(120,68,1) threadsPerThreadgroup:MTLSizeMake(32,1,1)];
    [enc endEncoding];
    [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {(void)done;(void)field;}];
    return YES;
}

BOOL fxfg_encode_registered_vt(id<MTLCommandBuffer> cb,id<MTLComputePipelineState> pipeline,
 FXFGVTField *field,FXFGVTGridCalibration calibration,FXFGColorViewport viewport,
 FXFGTextureStamp depthStamp,id<MTLTexture> depth,id<MTLTexture> output) {
    FXFGVTGridPlan plan;
    if (!registrationPlan(cb,pipeline,field,calibration,viewport,depthStamp,depth,output,&plan)) return NO;
    id<MTLTexture> coarse=field.grid;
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
