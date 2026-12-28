#import "FXFGVTBridge.h"
#import "FXFGTrace.h"
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#include <stdatomic.h>

@interface FXFGVTField ()
- (nullable instancetype)initWithMotion:(CVPixelBufferRef)motion
                                   cache:(CVMetalTextureCacheRef)cache
                                     old:(FXFGTextureStamp)previous
                                     now:(FXFGTextureStamp)current
                                deadline:(double)deadline;
@end

@implementation FXFGVTField {
    CVPixelBufferRef _buffer;
    CVMetalTextureRef _view;
}
- (instancetype)initWithMotion:(CVPixelBufferRef)motion cache:(CVMetalTextureCacheRef)cache
                             old:(FXFGTextureStamp)previous now:(FXFGTextureStamp)current
                        deadline:(double)deadline {
    if (!(self = [super init])) return nil;
    _buffer = (CVPixelBufferRef)CFRetain(motion);
    _view = fxfg_copy_apple_motion_texture(cache, motion);
    if (!_view || !CVMetalTextureGetTexture(_view)) return nil;
    _previousColor = previous; _currentColor = current; _deadline = deadline;
    return self;
}
- (id<MTLTexture>)grid { return CVMetalTextureGetTexture(_view); }
- (void)dealloc {
    if (_view) CFRelease(_view);
    if (_buffer) CFRelease(_buffer);
}
@end

static BOOL sameStream(FXFGStream a,FXFGStream b) {
    return a.context && a.swapchain && a.layer && a.generation &&
        a.context == b.context && a.swapchain == b.swapchain &&
        a.layer == b.layer && a.generation == b.generation;
}

@implementation FXFGVTBridge {
    FXFGVTFlow *_provider;
    FXFGAppleColorSurface *_previousSurface, *_currentSurface;
    FXFGTextureStamp _cachedCurrent; // Published only after GPU completion under _busy.
    id<MTLCommandQueue> _queue;
    id<MTLComputePipelineState> _luma;
    CVMetalTextureCacheRef _cache;
    dispatch_queue_t _worker;
    MTLSize _color, _grid;
    atomic_bool _busy;
}

- (instancetype)initWithQueue:(id<MTLCommandQueue>)queue
                  lumaPipeline:(id<MTLComputePipelineState>)luma
                     colorSize:(MTLSize)color
           calibratedGridSize:(MTLSize)expected {
    if (!(self = [super init]) || !queue.device || luma.device != queue.device ||
        !color.width || !color.height || color.width > 8192 || color.height > 8192 ||
        color.depth != 1 || !expected.width || !expected.height || expected.depth != 1 ||
        expected.width > color.width || expected.height > color.height) return nil;
    atomic_init(&_busy,false);
    _color=color; _grid=expected; _queue=queue; _luma=luma;
    if (CVMetalTextureCacheCreate(kCFAllocatorDefault,NULL,queue.device,NULL,&_cache)) return nil;
    _previousSurface=[[FXFGAppleColorSurface alloc] initWithCache:_cache width:color.width height:color.height luma:YES];
    _currentSurface=[[FXFGAppleColorSurface alloc] initWithCache:_cache width:color.width height:color.height luma:YES];
    OSStatus status=0;
    _provider=[[FXFGVTFlow alloc] initWithWidth:(uint32_t)color.width height:(uint32_t)color.height status:&status];
    _worker=dispatch_queue_create("Proton-FX.FXFG.VTMotion",DISPATCH_QUEUE_SERIAL);
    return _previousSurface && _currentSurface && _provider ? self : nil;
}

- (void)dealloc {
    if (_cache) CFRelease(_cache);
}

// Overlap the first hardware-session callback with pipeline and interpolator
// creation. These are our two *unused* staging planes and the private output,
// never a camera sample, a history seed or a drawable. No queue waits.
- (void)primeOnQueue:(id<MTLCommandQueue>)queue scratch:(id<MTLTexture>)scratch
          preparation:(dispatch_group_t)preparation {
    if (!preparation || !scratch || queue.device!=_queue.device ||
        scratch.width!=_color.width || scratch.height!=_color.height ||
        !(scratch.usage&MTLTextureUsageRenderTarget) ||
        atomic_exchange_explicit(&_busy,true,memory_order_acq_rel)) return;
    _cachedCurrent=(FXFGTextureStamp){0};
    id<MTLCommandBuffer> cb=[queue commandBuffer];
    MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
    pass.colorAttachments[0].texture=scratch;
    pass.colorAttachments[0].loadAction=MTLLoadActionClear;
    pass.colorAttachments[0].storeAction=MTLStoreActionStore;
    id<MTLRenderCommandEncoder> clear=[cb renderCommandEncoderWithDescriptor:pass];
    [clear endEncoding];
    if (!clear || ![_previousSurface encodeFrom:scratch on:cb lumaPipeline:_luma] ||
                  ![_currentSurface encodeFrom:scratch on:cb lumaPipeline:_luma]) {
        atomic_store_explicit(&_busy,false,memory_order_release);
        return;
    }
    dispatch_group_enter(preparation);
    void (^ready)(void)=^{
        atomic_store_explicit(&self->_busy,false,memory_order_release);
        dispatch_group_leave(preparation);
    };
    [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
        dispatch_async(self->_worker, ^{
            if (done.status!=MTLCommandBufferStatusCompleted) { ready(); return; }
            OSStatus s=[self->_provider submitPrevious:self->_previousSurface.pixelBuffer
                current:self->_currentSurface.pixelBuffer completion:^(OSStatus status,CVPixelBufferRef motion) {
                    (void)status; (void)motion;
                    ready();
                }];
            if (s) ready();
        });
    }];
    [cb commit];
}

- (BOOL)encodeOnProducer:(id<MTLCommandBuffer>)producer
                previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
           previousStamp:(FXFGTextureStamp)old currentStamp:(FXFGTextureStamp)now
                deadline:(double)deadline completion:(FXFGVTReady)completion {
    if (producer.commandQueue != _queue || producer.status != MTLCommandBufferStatusNotEnqueued ||
        !previous || !current || previous == current || previous.pixelFormat != current.pixelFormat ||
        old.width != _color.width || old.height != _color.height ||
        now.width != old.width || now.height != old.height ||
        previous.width != old.width || previous.height != old.height ||
        current.width != now.width || current.height != now.height ||
        !old.frame || now.frame<2 || old.frame!=now.frame-1 || !sameStream(old.stream,now.stream) ||
        !old.allocation || !now.allocation || old.allocation==now.allocation ||
        !isfinite(deadline) || deadline <= CACurrentMediaTime() ||
        atomic_exchange_explicit(&_busy,true,memory_order_acq_rel))
        return NO;
    // The last completed current image is this pair's previous image only
    // with exact stream, texture loan and serial provenance. Reuse its luma
    // surface, not its game texture. _busy retains both surfaces until VT
    // finishes consuming them. A gap, failure or stream change rebuilds both.
    const BOOL reuse = _color.width == 1920 && _color.height == 1080 &&
        sameStream(_cachedCurrent.stream,old.stream) &&
        _cachedCurrent.frame == old.frame && _cachedCurrent.allocation == old.allocation &&
        _cachedCurrent.width == old.width && _cachedCurrent.height == old.height;
    if (reuse) {
        FXFGAppleColorSurface *recycled = _previousSurface;
        _previousSurface = _currentSurface;
        _currentSurface = recycled;
    }
    _cachedCurrent = (FXFGTextureStamp){0};
    FXFGAppleColorSurface *previousLuma = _previousSurface, *currentLuma = _currentSurface;
    BOOL copied = (reuse || [previousLuma encodeFrom:previous on:producer lumaPipeline:_luma]) &&
                  [currentLuma encodeFrom:current on:producer lumaPipeline:_luma];
    // Keep both source leases through the producing command; even a partial
    // encode cannot have its staging texture reused early by the next offer.
    [producer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        (void)previous; (void)current;
        dispatch_async(self->_worker, ^{
            const BOOL complete = copied && done.status == MTLCommandBufferStatusCompleted;
            if (complete) self->_cachedCurrent = now;
            if (!complete || deadline <= CACurrentMediaTime()) {
                atomic_store_explicit(&self->_busy,false,memory_order_release);
                completion(nil);
                return;
            }
            fxfg_trace_event(done,"vt_submit",0,0);
            OSStatus s=[self->_provider submitPrevious:previousLuma.pixelBuffer
                                                current:currentLuma.pixelBuffer
                                     expectCurrentReuse:reuse
                                             completion:^(OSStatus status, CVPixelBufferRef motion) {
                fxfg_trace_event(done,"vt_complete",status,0);
                FXFGVTField *field=nil;
                if (!status && motion && deadline > CACurrentMediaTime() &&
                    CVPixelBufferGetWidth(motion)==self->_grid.width &&
                    CVPixelBufferGetHeight(motion)==self->_grid.height)
                    field=[[FXFGVTField alloc] initWithMotion:motion cache:self->_cache old:old now:now deadline:deadline];
                dispatch_async(self->_worker, ^{
                    atomic_store_explicit(&self->_busy,false,memory_order_release);
                    completion(deadline > CACurrentMediaTime() ? field : nil);
                });
            }];
            if (s) {
                atomic_store_explicit(&self->_busy,false,memory_order_release);
                completion(nil);
            }
        });
    }];
    return YES;
}
@end
