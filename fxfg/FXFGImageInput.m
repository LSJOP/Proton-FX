#import "FXFGImageInput.h"
#import "FXFGVTRegistration.h"
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#include <stdatomic.h>
#import "FXFGControl.h"
#import "FXFGTrace.h"
#include "FXFGImageFlight.h"
#include "FXFGDevLayerTag.h"

BOOL fxfg_image_extent_supported(NSUInteger width, NSUInteger height) {
    if (width == 1920 && height == 1080) return YES;
    if (width != 2560 || height != 1440) return NO;
    static dispatch_once_t once;
    static BOOL dev1440;
    dispatch_once(&once, ^{
        uint8_t scopedKey[FXFG_DEV_TAG_BYTES];
        const char *flag = getenv("PROTON_FX_FXFG_DEV_1440");
        const char *bound = getenv("PROTON_FX_FXFG_BOUND_SESSION");
        dev1440 = flag && !strcmp(flag, "1") && bound && !strcmp(bound, "1") &&
            fxfg_dev_layer_key(getenv("PROTON_FX_FXFG_DEV_LAYER_KEY"), scopedKey);
    });
    return dev1440;
}

@implementation FXFGImageInput {
    id<MTLCommandQueue> _generationQueue;
    FXFGVTBridge *_bridge;
    FXFGInterpolator *_interpolator;
    id<MTLComputePipelineState> _register, _compare;
    unsigned _compareMode;
    id<MTLComputePipelineState> _refine, _direct;
    id<MTLTexture> _refined;
    id<MTLRenderPipelineState> _protect;
    id<MTLTexture> _depth, _motion, _output;
    id<MTLBuffer> _changes;
    FXFGVTGridCalibration _grid;
    double _lastSource;
    uint64_t _lastEncodedFrame; // accessed only on _encoding
    atomic_bool _busy, _flatReady;
    dispatch_queue_t _encoding;
}
- (instancetype)initWithQueue:(id<MTLCommandQueue>)queue color:(id<MTLTexture>)color {
    return [self initWithQueue:queue color:color preparation:nil];
}
- (instancetype)initWithQueue:(id<MTLCommandQueue>)queue color:(id<MTLTexture>)color
                  preparation:(dispatch_group_t)preparation {
    if (!(self=[super init]) || !fxfg_image_extent_supported(color.width,color.height)) return nil;
    const BOOL native1440 = color.width==2560;
    _grid = native1440 ? (FXFGVTGridCalibration){2560,1440,160,90,8,8,16,16,2,true}
                       : (FXFGVTGridCalibration){1920,1080,120,68,8,8,16,16,1,true};
    const char *path=getenv("PROTON_FX_FXFG_INPUT_LIBRARY");
    if (!path) return nil;
    id<MTLLibrary> lib=[queue.device newLibraryWithURL:[NSURL fileURLWithPath:@(path)] error:NULL];
    if (!lib) return nil;
    // Source completion orders the texture reads across queues. The caller
    // retains both source textures until the presenter finishes its GPU copy.
    _generationQueue = native1440 ? queue : [queue.device newCommandQueue];
    if (!_generationQueue) return nil;
    atomic_init(&_busy,false);
    atomic_init(&_flatReady,false);
    _encoding=dispatch_queue_create("Proton-FX.FXFG.ImageEncode",DISPATCH_QUEUE_SERIAL);
    id<MTLComputePipelineState> luma=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_color_luma"] error:NULL];
    _compare=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_image_compare"] error:NULL];
    _bridge=[[FXFGVTBridge alloc] initWithQueue:queue lumaPipeline:luma colorSize:MTLSizeMake(color.width,color.height,1) calibratedGridSize:MTLSizeMake(_grid.gridWidth,_grid.gridHeight,1)];
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR32Float width:color.width height:color.height mipmapped:NO];
    d.storageMode=MTLStorageModePrivate;
    d.usage=MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget;
    _depth=[queue.device newTextureWithDescriptor:d];
    d.pixelFormat=MTLPixelFormatRG16Float; d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
    _motion=[queue.device newTextureWithDescriptor:d];
    d.pixelFormat=color.pixelFormat; d.usage=MTLTextureUsageShaderRead|MTLTextureUsageRenderTarget;
    _output=[queue.device newTextureWithDescriptor:d];
    if (preparation && !native1440 && _output)
        [_bridge primeOnQueue:_generationQueue scratch:_output preparation:preparation];
    _changes=[queue.device newBufferWithLength:sizeof(uint32_t) options:MTLResourceStorageModeShared];
    MTLRenderPipelineDescriptor *p=[MTLRenderPipelineDescriptor new];
    p.vertexFunction=[lib newFunctionWithName:@"fxfg_image_vs"];
    const char *mode=getenv("PROTON_FX_BETA10");
    _compareMode=fxfg_compare_mode();
    BOOL quality=_compareMode || (mode && !strcmp(mode,"quality1121"));
    if (!quality && !native1440 && mode && !strcmp(mode,"tail1121")) {
        id<MTLFunction> expand=[lib newFunctionWithName:@"fxfg_expand_flat_vt"];
        if (expand) _register=[queue.device newComputePipelineStateWithFunction:expand error:NULL];
        if (_register.maxTotalThreadsPerThreadgroup<64) _register=nil;
    }
    if (!_register)
        _register=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_register_vt_grid"] error:NULL];
    p.fragmentFunction=[lib newFunctionWithName:quality ? @"fxfg_image_quality" : @"fxfg_image_protect_motion"];
    if (_compareMode==2) p.fragmentFunction=[lib newFunctionWithName:@"fxfg_image_quality_audit"];
    if (quality && mode && (!strcmp(mode,"repair1121") || !strcmp(mode,"rebase1121") || !strcmp(mode,"split1121") || !strcmp(mode,"tail1121"))) {
        if (native1440) return nil;
        if (_compareMode==1 && !strcmp(mode,"tail1121")) {
            id<MTLFunction> fn=[lib newFunctionWithName:@"fxfg_refine_flat_vt"];
            if (fn) _direct=[queue.device newComputePipelineStateWithFunction:fn error:NULL];
            if (_direct.maxTotalThreadsPerThreadgroup<64) _direct=nil;
        }
        if (!_direct) {
            _refine=[queue.device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"fxfg_refine_motion"] error:NULL];
            d.pixelFormat=MTLPixelFormatRG16Float;
            d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
            _refined=[queue.device newTextureWithDescriptor:d];
            if (!_refined || _refine.maxTotalThreadsPerThreadgroup<256) return nil;
        }
    }
    if (!p.fragmentFunction) return nil;
    p.colorAttachments[0].pixelFormat=color.pixelFormat;
    id<MTLFunction> legacy=p.fragmentFunction;
    if (_direct) {
        id<MTLFunction> local=[lib newFunctionWithName:@"fxfg_image_local_motion"];
        if (local) {
            p.fragmentFunction=local;
            _protect=[queue.device newRenderPipelineStateWithDescriptor:p error:NULL];
        }
    }
    if (!_protect) {
        p.fragmentFunction=legacy;
        _protect=[queue.device newRenderPipelineStateWithDescriptor:p error:NULL];
    }
    _interpolator=[[FXFGInterpolator alloc] initWithColor:color depth:_depth motion:_motion];
    return _bridge && _register && _compare && _protect && _interpolator && _changes && _output ? self : nil;
}
// Uniform image-mode depth is immutable for this owner's lifetime. Initialize
// on the consuming queue. A failed command cannot publish a successful clear.
- (BOOL)prepareFlatDepth:(id<MTLCommandBuffer>)cb {
    if (atomic_load_explicit(&_flatReady,memory_order_acquire)) return YES;
    MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture=_depth;
    pass.colorAttachments[0].loadAction=MTLLoadActionClear;
    pass.colorAttachments[0].storeAction=MTLStoreActionStore;
    pass.colorAttachments[0].clearColor=MTLClearColorMake(.5,0,0,1);
    id<MTLRenderCommandEncoder> clear=[cb renderCommandEncoderWithDescriptor:pass];
    if (!clear) return NO;
    [clear endEncoding];
    [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
        if (done.status==MTLCommandBufferStatusCompleted)
            atomic_store_explicit(&self->_flatReady,true,memory_order_release);
    }];
    return YES;
}
- (BOOL)encodeOn:(id<MTLCommandBuffer>)producer previous:(id<MTLTexture>)previous
        current:(id<MTLTexture>)current pair:(FXFGOffscreenColors)pair deadline:(double)deadline
     authorized:(BOOL (^)(void))authorized
     completion:(void (^)(id<MTLCommandBuffer>,id<MTLTexture>))completion {
    const double now=CACurrentMediaTime(), delta=_lastSource ? now-_lastSource : 1.0/60.0;
    _lastSource=now;
    if (!fxfg_image_interval_valid(delta) || !authorized()) return NO;
    if (atomic_exchange_explicit(&_busy,true,memory_order_acq_rel)) {
        fxfg_image_record_fallback(FXFGImageMotionBusy); return NO;
    }
    *(uint32_t *)_changes.contents=0;
    id<MTLComputeCommandEncoder> compare=[producer computeCommandEncoder];
    if (!compare) { fxfg_image_record_fallback(FXFGImageEncodeFailed); atomic_store(&_busy,false); return NO; }
    [compare setComputePipelineState:_compare];
    [compare setTexture:previous atIndex:0]; [compare setTexture:current atIndex:1];
    [compare setBuffer:_changes offset:0 atIndex:0];
    [compare dispatchThreadgroups:MTLSizeMake(8,8,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [compare endEncoding];
    __block FXFGImageFlight flight = {0};
    __block double motionDeadline=deadline;
    void (^deliverOriginal)(void) = ^{
        self->_lastEncodedFrame=0;
        [self->_interpolator invalidateBoundHistory];
        id<MTLCommandBuffer> fallback = [self->_generationQueue commandBuffer];
        fxfg_trace_inherit(producer,fallback);
        fxfg_trace_event(producer,"motion_fallback",0,0);
        completion(fallback,nil);
        [fallback commit];
    };
    [producer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        dispatch_async(self->_encoding, ^{
            // The original image has an independent bound after its GPU work ends.
            const double bound=deadline;
            motionDeadline=bound;
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(fmax(0,bound-CACurrentMediaTime())*NSEC_PER_SEC)), self->_encoding, ^{
                FXFGImageAction action=fxfg_image_flight(&flight,NO,done.status==MTLCommandBufferStatusCompleted,NO,NO,CACurrentMediaTime(),bound);
                if (action==FXFGImageOriginal) {
                    fxfg_trace_event(done,"motion_deadline",bound,0);
                    fxfg_image_record_fallback(done.status==MTLCommandBufferStatusCompleted ? FXFGImageMotionTimeout : FXFGImageSourceFailed);
                    deliverOriginal();
                }
            });
        });
    }];
    BOOL accepted=[_bridge encodeOnProducer:producer previous:previous current:current previousStamp:pair.previousColor currentStamp:pair.currentColor deadline:deadline completion:^(FXFGVTField *field) {
      dispatch_async(self->_encoding, ^{
        if (flight.delivered) {
            atomic_store_explicit(&self->_busy,false,memory_order_release); return;
        }
        fxfg_trace_event(producer,"motion_callback",field!=nil,flight.delivered);
        BOOL cut=*(uint32_t *)self->_changes.contents > 2048;
        FXFGImageAction action=fxfg_image_flight(&flight,YES,producer.status==MTLCommandBufferStatusCompleted,field!=nil,cut,CACurrentMediaTime(),motionDeadline);
        atomic_store_explicit(&self->_busy,false,memory_order_release);
        if (action==FXFGImageDiscard) return;
        // A motion callback can return after OFF or after a new admission.
        if (!authorized()) { deliverOriginal(); return; }
        if (action==FXFGImageOriginal) {
            fxfg_image_record_fallback(producer.status!=MTLCommandBufferStatusCompleted ? FXFGImageSourceFailed
                : cut ? FXFGImageSceneCut : FXFGImageMotionTimeout);
            deliverOriginal(); return;
        }
        // A timely motion callback can still lose its slot before Metal encoding.
        // Return the original through the same bounded path without writing stderr.
        if (CACurrentMediaTime()>=deadline) {
            fxfg_image_record_fallback(FXFGImageDeadlineMissed);
            deliverOriginal(); return;
        }
        id<MTLCommandBuffer> cb=[self->_generationQueue commandBuffer];
        fxfg_trace_inherit(producer,cb);
        fxfg_trace_event(cb,"metalfx_begin",0,0);
        id<MTLTexture> generated=nil;
        id<MTLTexture> motion=self->_motion;
        if (field && !cut && deadline>CACurrentMediaTime()) {
            FXFGTextureStamp depth=pair.currentColor; depth.allocation=3;
            FXFGColorViewport viewport={0,0,self->_grid.colorWidth,self->_grid.colorHeight};
            if (authorized() && [self prepareFlatDepth:cb] && (self->_direct ?
                fxfg_encode_flat_vt(cb,self->_direct,field,self->_grid,viewport,depth,self->_depth,self->_motion,previous,current) :
                fxfg_encode_registered_vt(cb,self->_register,field,self->_grid,viewport,depth,self->_depth,self->_motion))) {
                if (self->_refine) {
                    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
                    [enc setComputePipelineState:self->_refine];
                    [enc setTexture:previous atIndex:0];[enc setTexture:current atIndex:1];
                    [enc setTexture:self->_motion atIndex:2];[enc setTexture:self->_refined atIndex:3];
                    [enc dispatchThreadgroups:MTLSizeMake(120,68,1) threadsPerThreadgroup:MTLSizeMake(16,16,1)];
                    [enc endEncoding];
                    if (enc) motion=self->_refined;
                    fxfg_trace_event(cb,"motion_refine",enc!=nil,0);
                }
                // Image approximation only: constant normalized depth, zero jitter,
                // a finite pinhole camera and backward motion in output pixels.
                FXFGCamera camera={.nearPlane=.1f,.farPlane=100,.verticalFOV=60,.aspectRatio=16.f/9.f,.motionVectorScale={1,1}};
                BOOL reset = !fxfg_image_adjacent(self->_lastEncodedFrame, pair.currentColor.frame);
                generated=[self->_interpolator encodeOn:cb previousColor:previous currentColor:current depth:self->_depth motion:motion camera:camera deltaTime:(float)delta resetHistory:reset];
                self->_lastEncodedFrame = pair.currentColor.frame;
            }
        } else {
            [self->_interpolator invalidateBoundHistory];
            fxfg_image_record_fallback(FXFGImageDeadlineMissed);
        }
        // Two sampled aggregate counters. No image data leaves the GPU.
        id<MTLBuffer> counts=nil;
        if (generated && self->_compareMode==2) {
            counts=[cb.device newBufferWithLength:2*sizeof(uint32_t) options:MTLResourceStorageModeShared];
            if (!counts) generated=nil;
        }
        if (generated) {
            MTLRenderPassDescriptor *p=[MTLRenderPassDescriptor renderPassDescriptor];
            p.colorAttachments[0].texture=self->_output;
            p.colorAttachments[0].loadAction=MTLLoadActionDontCare;
            p.colorAttachments[0].storeAction=MTLStoreActionStore;
            id<MTLRenderCommandEncoder> e=[cb renderCommandEncoderWithDescriptor:p];
            if (e) {
                [e setRenderPipelineState:self->_protect];
                if (counts) [e setFragmentBuffer:counts offset:0 atIndex:0];
                [e setFragmentTexture:previous atIndex:0]; [e setFragmentTexture:current atIndex:1];
                [e setFragmentTexture:generated atIndex:2];
                [e setFragmentTexture:motion atIndex:3];
                [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3]; [e endEncoding];
                generated=self->_output;
            } else generated=nil;
        }
        fxfg_trace_event(cb,"metalfx_encoded",generated!=nil,self->_compareMode);
        [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
            fxfg_trace_event(done,"metalfx_gpu_done",done.GPUStartTime,done.GPUEndTime);
            if (counts && done.status==MTLCommandBufferStatusCompleted) {
                const uint32_t *v=counts.contents;
                fxfg_trace_event(done,"quality_samples",v[0],v[1]);
            }
        }];
        completion(cb,generated);
        fxfg_trace_event(cb,"metalfx_commit",0,0);
        [cb commit];
      });
    }];
    if (!accepted) {
        // The bridge refused before accepting ownership. Its producer still drains.
        flight.delivered=true;
        [producer addCompletedHandler:^(id<MTLCommandBuffer> done) {
            (void)done;
            dispatch_async(self->_encoding, ^{ atomic_store(&self->_busy,false); });
        }];
    }
    return accepted;
}
@end
