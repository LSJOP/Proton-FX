#import "FXFGPresenter.h"
#import "FXFGControl.h"
extern void fxfg_image_record_fallback(FXFGImageFallback reason) __attribute__((weak_import));
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#include <stdatomic.h>
#include <stdio.h>

typedef enum {
    FXFGMidpointExpiredBeforeDrawable,
    FXFGMidpointDrawableUnavailable,
    FXFGMidpointExpiredAfterDrawable,
    FXFGMidpointCopyOrDeadline,
    FXFGMidpointSubmitted
} FXFGMidpointStage;

static void traceMidpoint(FXFGMidpointStage stage, CFTimeInterval deadline) {
    if (stage != FXFGMidpointSubmitted && getenv("PROTON_FX_FXFG_IMAGE") && fxfg_image_record_fallback)
        fxfg_image_record_fallback(FXFGImageDeadlineMissed);
    static dispatch_once_t once;
    static BOOL enabled;
    static atomic_uint seen;
    static const char *const labels[] = {
        "expired_before_drawable", "drawable_unavailable", "expired_after_drawable",
        "copy_or_deadline", "submitted"
    };
    dispatch_once(&once, ^{
        const char *value = getenv("PROTON_FX_FXFG_FIXTURE_TRACE");
        enabled = value && !strcmp(value, "1");
    });
    if (!enabled) return;
    unsigned mask = 1u << stage;
    if (atomic_load_explicit(&seen, memory_order_relaxed) & mask) return;
    if (atomic_fetch_or_explicit(&seen, mask, memory_order_relaxed) & mask) return;
    fprintf(stderr, "FXFG_MIDPOINT_TRACE %s deadline_ms=%.2f\n", labels[stage],
        deadline ? (deadline - CACurrentMediaTime()) * 1000 : 0);
}

@implementation FXFGPresenter {
    __weak CAMetalLayer *_layer;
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
    return [self offerReal:real generated:generated after:producer frameInterval:interval
           latestGeneratedAt:0 feedback:feedback completion:completion];
}

- (BOOL)offerReal:(id<MTLTexture>)real generated:(id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer frameInterval:(CFTimeInterval)interval
 latestGeneratedAt:(CFTimeInterval)deadline
         feedback:(void (^)(BOOL, CFTimeInterval))feedback completion:(void (^)(BOOL))completion {
    return [self offerReal:real generated:generated after:producer frameInterval:interval
        latestGeneratedAt:deadline generatedTargetAt:0 realTargetAt:0 feedback:feedback completion:completion];
}

- (BOOL)offerReal:(id<MTLTexture>)real generated:(id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer frameInterval:(CFTimeInterval)interval
 latestGeneratedAt:(CFTimeInterval)deadline generatedTargetAt:(CFTimeInterval)generatedAt
     realTargetAt:(CFTimeInterval)realAt
         feedback:(void (^)(BOOL, CFTimeInterval))feedback completion:(void (^)(BOOL))completion {
    CAMetalLayer *layer = _layer;
    if (!layer || !real || producer.device != _queue.device || !isfinite(interval) ||
        !isfinite(deadline) || !isfinite(generatedAt) || !isfinite(realAt) ||
        deadline < 0 || generatedAt < 0 || realAt < 0 || interval < 0 ||
        (generated && (interval == 0 ||
            (realAt > 0 && !(generatedAt > 0 && generatedAt <= deadline && deadline < realAt))))) return NO;
    @synchronized(self) {
        if (_stopped || _busy) return NO;
        _busy = YES;
    }

    [producer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        // A failed producer never leaves a GPU wait for an event that cannot be signaled.
        BOOL ready = done.status == MTLCommandBufferStatusCompleted;
        dispatch_async(self->_presentThread, ^{
            @autoreleasepool {
                BOOL submitted = ready && [self presentReal:real onLayer:layer generated:generated
                                                  interval:interval deadline:deadline generatedTargetAt:generatedAt realTargetAt:realAt feedback:feedback];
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

- (BOOL)presentReal:(id<MTLTexture>)real onLayer:(CAMetalLayer *)layer generated:(id<MTLTexture>)generated
           interval:(CFTimeInterval)interval deadline:(CFTimeInterval)deadline
   generatedTargetAt:(CFTimeInterval)generatedAt realTargetAt:(CFTimeInterval)realAt
           feedback:(void (^)(BOOL, CFTimeInterval))feedback {
    if (layer.hidden || !layer.allowsNextDrawableTimeout || layer.framebufferOnly ||
        layer.presentsWithTransaction || layer.maximumDrawableCount != 3 ||
        layer.drawableSize.width != real.width || layer.drawableSize.height != real.height) return NO;
    // Preflight the real copy before committing either drawable. The serial queue is
    // the sole acquisition owner and orders the generated frame before its endpoint.
    BOOL eligibleMidpoint = generated && (deadline == 0 || CACurrentMediaTime() < deadline);
    id<CAMetalDrawable> midpoint = eligibleMidpoint ? [layer nextDrawable] : nil;
    if (generated && !midpoint)
        traceMidpoint(eligibleMidpoint ? FXFGMidpointDrawableUnavailable : FXFGMidpointExpiredBeforeDrawable, deadline);
    id<CAMetalDrawable> realDrawable = [layer nextDrawable];
    id<MTLCommandBuffer> realBuffer = [_queue commandBuffer];
    if (![self encode:real into:realDrawable buffer:realBuffer]) return NO;
    id<MTLCommandBuffer> submittedMidpoint = nil;
    if (midpoint && (deadline == 0 || CACurrentMediaTime() < deadline)) {
        id<MTLCommandBuffer> midpointBuffer = [_queue commandBuffer];
        if ([self encode:generated into:midpoint buffer:midpointBuffer] &&
            (deadline == 0 || CACurrentMediaTime() < deadline)) {
            submittedMidpoint = midpointBuffer;
            [midpoint addPresentedHandler:^(id<MTLDrawable> drawable) {
                feedback(YES, drawable.presentedTime);
            }];
            if (realAt > 0)
                [midpointBuffer presentDrawable:midpoint atTime:generatedAt];
            else
                [midpointBuffer presentDrawable:midpoint afterMinimumDuration:interval / 2];
            [midpointBuffer commit];
            traceMidpoint(FXFGMidpointSubmitted, deadline);
        } else {
            traceMidpoint(FXFGMidpointCopyOrDeadline, deadline);
            generated = nil;
        }
    } else {
        if (midpoint) traceMidpoint(FXFGMidpointExpiredAfterDrawable, deadline);
        generated = nil;
    }
    [realDrawable addPresentedHandler:^(id<MTLDrawable> drawable) {
        feedback(NO, drawable.presentedTime);
    }];
    if (realAt > 0) {
        if (realAt > CACurrentMediaTime())
            [realBuffer presentDrawable:realDrawable atTime:realAt];
        else
            [realBuffer presentDrawable:realDrawable];
    } else if (interval > 0)
        [realBuffer presentDrawable:realDrawable afterMinimumDuration:generated ? interval / 2 : interval];
    else
        [realBuffer presentDrawable:realDrawable];
    [realBuffer commit];
    [realBuffer waitUntilCompleted];
    return realBuffer.status == MTLCommandBufferStatusCompleted &&
           (!submittedMidpoint || submittedMidpoint.status == MTLCommandBufferStatusCompleted);
}
@end
