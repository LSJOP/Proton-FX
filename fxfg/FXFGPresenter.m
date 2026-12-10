#import "FXFGPresenter.h"
#include <math.h>

@implementation FXFGPresenter {
    CAMetalLayer *_layer;
    id<MTLCommandQueue> _queue;
    dispatch_queue_t _presentThread;
    BOOL _busy;
    BOOL _stopped;
    NSMutableArray<dispatch_block_t> *_drainCallbacks;
}

+ (BOOL)scheduleAcquiredReal:(id<CAMetalDrawable>)drawable
                          on:(id<MTLCommandBuffer>)buffer
             minimumDuration:(CFTimeInterval)duration
                       timed:(BOOL)timed {
    if (!drawable.layer.superlayer || drawable.layer.hidden ||
        drawable.layer.presentsWithTransaction || buffer.status != MTLCommandBufferStatusNotEnqueued ||
        buffer.device != drawable.texture.device || (timed && (!isfinite(duration) || duration < 0)))
        return NO;
    if (timed) [buffer presentDrawable:drawable afterMinimumDuration:duration];
    else [buffer presentDrawable:drawable];
    return YES;
}

- (instancetype)initWithLayer:(CAMetalLayer *)layer {
    self = [super init];
    if (!self || !layer.device || !layer.allowsNextDrawableTimeout ||
        layer.maximumDrawableCount != 3 || layer.presentsWithTransaction) return nil;
    _layer = layer;
    _queue = [layer.device newCommandQueue];
    _presentThread = dispatch_queue_create("Proton-FX.FXFG.present", DISPATCH_QUEUE_SERIAL);

    return _queue ? self : nil;
}

- (BOOL)encode:(id<MTLTexture>)source into:(id<CAMetalDrawable>)drawable
        buffer:(id<MTLCommandBuffer>)buffer {
    id<MTLTexture> target = drawable.texture;
    if (!target || !buffer || source.device != target.device || source.pixelFormat != target.pixelFormat ||
        source.width != target.width || source.height != target.height) return NO;
    id<MTLBlitCommandEncoder> blit = [buffer blitCommandEncoder];
    if (!blit) return NO;
    [blit copyFromTexture:source toTexture:target];
    [blit endEncoding];
    return YES;
}

- (void)stopAndDrain:(dispatch_block_t)drained {
    @synchronized(self) {
        _stopped = YES;
        if (_busy) {
            if (!_drainCallbacks) _drainCallbacks = [NSMutableArray array];
            [_drainCallbacks addObject:[drained copy]];
            return;
        }
    }
    dispatch_async(_presentThread, drained);
}

- (BOOL)offerReal:(id<MTLTexture>)real generated:(id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer frameInterval:(CFTimeInterval)interval
         feedback:(void (^)(BOOL, CFTimeInterval))feedback completion:(void (^)(BOOL))completion {
    if (!real || producer.device != _queue.device || !isfinite(interval) || interval <= 0) return NO;
    @synchronized(self) {
        if (_stopped || _busy) return NO;
        _busy = YES;
    }

    [producer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        // A failed producer never leaves a GPU wait for an event that cannot be signaled.
        BOOL ready = done.status == MTLCommandBufferStatusCompleted;
        dispatch_async(self->_presentThread, ^{
            @autoreleasepool {
                BOOL submitted = ready && [self presentReal:real generated:generated
                                                  interval:interval feedback:feedback];
                NSArray<dispatch_block_t> *callbacks;
                @synchronized(self) {
                    self->_busy = NO;
                    callbacks = self->_drainCallbacks;
                    self->_drainCallbacks = nil;
                }
                completion(submitted);
                for (dispatch_block_t callback in callbacks) callback();
            }
        });
    }];
    return YES;
}

- (BOOL)presentReal:(id<MTLTexture>)real generated:(id<MTLTexture>)generated
           interval:(CFTimeInterval)interval feedback:(void (^)(BOOL, CFTimeInterval))feedback {
    if (_layer.hidden || !_layer.allowsNextDrawableTimeout || _layer.framebufferOnly ||
        _layer.presentsWithTransaction || _layer.maximumDrawableCount != 3 ||
        _layer.drawableSize.width != real.width || _layer.drawableSize.height != real.height) return NO;
    // Preflight the real copy before committing either drawable. The serial queue is
    // the sole acquisition owner and orders the generated frame before its endpoint.
    id<CAMetalDrawable> midpoint = generated ? [_layer nextDrawable] : nil;
    id<CAMetalDrawable> realDrawable = [_layer nextDrawable];
    id<MTLCommandBuffer> realBuffer = [_queue commandBuffer];
    if (![self encode:real into:realDrawable buffer:realBuffer]) return NO;
    if (midpoint) {
        id<MTLCommandBuffer> midpointBuffer = [_queue commandBuffer];
        if ([self encode:generated into:midpoint buffer:midpointBuffer]) {
            [midpoint addPresentedHandler:^(id<MTLDrawable> drawable) {
                feedback(YES, drawable.presentedTime);
            }];
            [midpointBuffer presentDrawable:midpoint afterMinimumDuration:interval / 2];
            [midpointBuffer commit];
        } else {
            generated = nil;
        }
    } else {
        generated = nil;
    }
    [realDrawable addPresentedHandler:^(id<MTLDrawable> drawable) {
        feedback(NO, drawable.presentedTime);
    }];
    [realBuffer presentDrawable:realDrawable afterMinimumDuration:generated ? interval / 2 : interval];
    [realBuffer commit];
    [realBuffer waitUntilCompleted];
    return realBuffer.status == MTLCommandBufferStatusCompleted;
}
@end
