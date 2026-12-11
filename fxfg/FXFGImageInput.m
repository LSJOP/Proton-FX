#import "FXFGImageInput.h"
#import "FXFGVTRegistration.h"
#import <QuartzCore/QuartzCore.h>
#include <math.h>

@implementation FXFGImageInput {
    id<MTLCommandQueue> _queue;
    FXFGVTBridge *_bridge;
    FXFGInterpolator *_interpolator;
    id<MTLComputePipelineState> _register, _compare;
    id<MTLRenderPipelineState> _protect;
    id<MTLTexture> _depth, _motion, _output;
    id<MTLBuffer> _changes;
    double _lastSource;
}
- (instancetype)initWithQueue:(id<MTLCommandQueue>)queue color:(id<MTLTexture>)color {
    if (!(self=[super init]) || color.width!=1920 || color.height!=1080) return nil;
    const char *path=getenv("PROTON_FX_FXFG_INPUT_LIBRARY");
    if (!path) return nil;
    id<MTLLibrary> lib=[queue.device newLibraryWithURL:[NSURL fileURLWithPath:@(path)] error:NULL];
    if (!lib) return nil;
    _queue=queue;
    id<MTLComputePipelineState> luma=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_color_luma"] error:NULL];
    _register=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_register_vt_grid"] error:NULL];
    _compare=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_image_compare"] error:NULL];
    _bridge=[[FXFGVTBridge alloc] initWithQueue:queue lumaPipeline:luma colorSize:MTLSizeMake(1920,1080,1) calibratedGridSize:MTLSizeMake(120,68,1)];
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR32Float width:1920 height:1080 mipmapped:NO];
    d.storageMode=MTLStorageModePrivate;
    d.usage=MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget;
    _depth=[queue.device newTextureWithDescriptor:d];
    d.pixelFormat=MTLPixelFormatRG16Float; d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
    _motion=[queue.device newTextureWithDescriptor:d];
    d.pixelFormat=color.pixelFormat; d.usage=MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget;
    _output=[queue.device newTextureWithDescriptor:d];
    _changes=[queue.device newBufferWithLength:sizeof(uint32_t) options:MTLResourceStorageModeShared];
    MTLRenderPipelineDescriptor *p=[MTLRenderPipelineDescriptor new];
    p.vertexFunction=[lib newFunctionWithName:@"fxfg_image_vs"];
    p.fragmentFunction=[lib newFunctionWithName:@"fxfg_image_protect"];
    p.colorAttachments[0].pixelFormat=color.pixelFormat;
    _protect=[queue.device newRenderPipelineStateWithDescriptor:p error:NULL];
    _interpolator=[[FXFGInterpolator alloc] initWithColor:color depth:_depth motion:_motion];
    return _bridge && _register && _compare && _protect && _interpolator && _changes && _output ? self : nil;
}
- (BOOL)encodeOn:(id<MTLCommandBuffer>)producer previous:(id<MTLTexture>)previous
        current:(id<MTLTexture>)current pair:(FXFGOffscreenColors)pair deadline:(double)deadline
     completion:(void (^)(id<MTLCommandBuffer>,id<MTLTexture>))completion {
    const double now=CACurrentMediaTime(), delta=_lastSource ? now-_lastSource : 1.0/60.0;
    _lastSource=now;
    if (!isfinite(delta) || delta<=0 || delta>.25) return NO;
    *(uint32_t *)_changes.contents=0;
    MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture=_depth;
    pass.colorAttachments[0].loadAction=MTLLoadActionClear;
    pass.colorAttachments[0].storeAction=MTLStoreActionStore;
    pass.colorAttachments[0].clearColor=MTLClearColorMake(.5,0,0,1);
    id<MTLRenderCommandEncoder> clear=[producer renderCommandEncoderWithDescriptor:pass];
    if (!clear) return NO;
    [clear endEncoding];
    id<MTLComputeCommandEncoder> compare=[producer computeCommandEncoder];
    if (!compare) return NO;
    [compare setComputePipelineState:_compare];
    [compare setTexture:previous atIndex:0]; [compare setTexture:current atIndex:1];
    [compare setBuffer:_changes offset:0 atIndex:0];
    [compare dispatchThreadgroups:MTLSizeMake(8,8,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [compare endEncoding];
    return [_bridge encodeOnProducer:producer previous:previous current:current previousStamp:pair.previousColor currentStamp:pair.currentColor deadline:deadline completion:^(FXFGVTField *field) {
        id<MTLCommandBuffer> cb=[self->_queue commandBuffer];
        BOOL cut=*(uint32_t *)self->_changes.contents > 2048;
        id<MTLTexture> generated=nil;
        if (field && !cut && deadline>CACurrentMediaTime()) {
            FXFGTextureStamp depth=pair.currentColor; depth.allocation=3;
            FXFGVTGridCalibration grid={1920,1080,120,68,8,8,16,16,1,true};
            FXFGColorViewport viewport={0,0,1920,1080};
            if (fxfg_encode_registered_vt(cb,self->_register,field,grid,viewport,depth,self->_depth,self->_motion)) {
                // Image approximation only: constant normalized depth, zero jitter,
                // a finite pinhole camera and backward motion in output pixels.
                FXFGCamera camera={.nearPlane=.1f,.farPlane=100,.verticalFOV=60,.aspectRatio=16.f/9.f,.motionVectorScale={1,1}};
                generated=[self->_interpolator encodeOn:cb previousColor:previous currentColor:current depth:self->_depth motion:self->_motion camera:camera deltaTime:(float)delta resetHistory:NO];
            }
        } else {
            [self->_interpolator invalidateBoundHistory];
            fprintf(stderr,"FXFG_IMAGE_FALLBACK %s\n",cut ? "scene_cut" : "motion_late_or_missing");
        }
        if (generated) {
            MTLRenderPassDescriptor *p=[MTLRenderPassDescriptor renderPassDescriptor];
            p.colorAttachments[0].texture=self->_output;
            p.colorAttachments[0].loadAction=MTLLoadActionDontCare;
            p.colorAttachments[0].storeAction=MTLStoreActionStore;
            id<MTLRenderCommandEncoder> e=[cb renderCommandEncoderWithDescriptor:p];
            if (e) {
                [e setRenderPipelineState:self->_protect];
                [e setFragmentTexture:previous atIndex:0]; [e setFragmentTexture:current atIndex:1];
                [e setFragmentTexture:generated atIndex:2];
                [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3]; [e endEncoding];
                generated=self->_output;
            } else generated=nil;
        }
        completion(cb,generated);
        [cb commit];
    }];
}
@end
