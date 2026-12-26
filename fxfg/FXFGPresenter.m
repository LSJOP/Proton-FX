#import "FXFGPresenter.h"
#ifdef FXFG_HOST
#import "FXFGControl.h"
#import "FXFGTrace.h"
#else
#define fxfg_trace_event(...) ((void)0)
#define fxfg_trace_dump(...) ((void)0)
#define fxfg_trace_inherit(...) ((void)0)
#endif
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#import <objc/runtime.h>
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
#ifdef FXFG_HOST
    if (stage != FXFGMidpointSubmitted && getenv("PROTON_FX_FXFG_IMAGE"))
        fxfg_image_record_fallback(FXFGImageDeadlineMissed);
#endif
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

// A receipt belongs to one submission. A delayed callback can only update
// its own marker, never the tail of another layer or a newly enabled session.
@interface FXFGHandoffReceipt : NSObject
@property(atomic) BOOL shown;
@end
@implementation FXFGHandoffReceipt
@end

@interface FXFGHandoff : NSObject
@property(nonatomic) double until;
@property(nonatomic,strong) FXFGHandoffReceipt *tail;
@end
@implementation FXFGHandoff
@end

@implementation FXFGPresenter {
    __weak CAMetalLayer *_layer;
    id<MTLCommandQueue> _queue;
    dispatch_queue_t _presentThread;
    BOOL _busy;
    BOOL _stopped;
    uint64_t _ordinal, _lateOrdinal; // serial queue
    uint64_t _shownOrdinal; // guarded with _shownAt
    double _shownAt;
    CFTimeInterval _lastImageEndpointAt; // Owned by the serial presentation queue.
    NSMutableArray<dispatch_block_t> *_drainCallbacks;
}

static char handoffKey;
+ (void)beginHandoff:(CAMetalLayer *)layer {
    @synchronized(layer) {
        FXFGHandoff *state=[FXFGHandoff new];
        state.until=CACurrentMediaTime()+.075;
        objc_setAssociatedObject(layer,&handoffKey,state,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
}
+ (void)endHandoff:(CAMetalLayer *)layer {
    @synchronized(layer) {
        objc_setAssociatedObject(layer,&handoffKey,nil,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    }
}
+ (BOOL)handoffActive:(CAMetalLayer *)layer {
    if (!objc_getAssociatedObject(layer,&handoffKey)) return NO;
    @synchronized(layer) {
        FXFGHandoff *state=objc_getAssociatedObject(layer,&handoffKey);
        if (!state) return NO;
        double elapsed=CACurrentMediaTime()-state.until;
        // Do not switch to ASAP on top of a still queued timed present.
        // Bound the extension to two source intervals even if occluded.
        if (elapsed<0 || (elapsed<2./60 && state.tail && !state.tail.shown)) return YES;
        objc_setAssociatedObject(layer,&handoffKey,nil,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        return NO;
    }
}

+ (BOOL)scheduleHandoff:(id<CAMetalDrawable>)drawable on:(id<MTLCommandBuffer>)buffer
        minimumDuration:(CFTimeInterval)duration {
    CAMetalLayer *layer=drawable.layer;
    if (!objc_getAssociatedObject(layer,&handoffKey)) return NO;
    @synchronized(layer) {
        if (![self handoffActive:layer]) return NO;
        FXFGHandoff *state=objc_getAssociatedObject(layer,&handoffKey);
        if (![self scheduleAcquiredReal:drawable on:buffer minimumDuration:duration timed:YES])
            return NO;
        FXFGHandoffReceipt *receipt=[FXFGHandoffReceipt new];
        state.tail=receipt;
        [drawable addPresentedHandler:^(id<MTLDrawable> shown) {
            double time=shown.presentedTime;
            receipt.shown=isfinite(time) && time>0;
        }];
        return YES;
    }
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
    return [self offerReal:real generated:generated after:producer frameInterval:interval
        latestGeneratedAt:deadline generatedTargetAt:generatedAt realTargetAt:realAt
        authorizeGenerated:nil feedback:feedback completion:completion];
}

- (BOOL)offerReal:(id<MTLTexture>)real generated:(id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer frameInterval:(CFTimeInterval)interval
 latestGeneratedAt:(CFTimeInterval)deadline generatedTargetAt:(CFTimeInterval)generatedAt
     realTargetAt:(CFTimeInterval)realAt authorizeGenerated:(BOOL (^)(void))authorize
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
                                                  interval:interval deadline:deadline generatedTargetAt:generatedAt realTargetAt:realAt producer:done authorizeGenerated:authorize
                                                  feedback:feedback];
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
           producer:(id<MTLCommandBuffer>)producer authorizeGenerated:(BOOL (^)(void))authorize
           feedback:(void (^)(BOOL, CFTimeInterval))feedback {
    if (layer.hidden || !layer.allowsNextDrawableTimeout || layer.framebufferOnly ||
        layer.presentsWithTransaction || layer.maximumDrawableCount != 3 ||
        layer.drawableSize.width != real.width || layer.drawableSize.height != real.height ||
        layer.device != real.device || layer.pixelFormat != real.pixelFormat) return NO;
    // Validate the original before acquiring any drawable. The serial queue
    // remains the sole acquisition owner for this layer.
    BOOL eligibleMidpoint = generated && (!authorize || authorize()) &&
                            (deadline == 0 || CACurrentMediaTime() < deadline);
    fxfg_trace_event(producer,"drawable_mid_begin",deadline,realAt);
    CFTimeInterval acquisition=CACurrentMediaTime();
    id<CAMetalDrawable> midpoint = eligibleMidpoint ? [layer nextDrawable] : nil;
    fxfg_trace_event(producer,"drawable_mid_end",CACurrentMediaTime()-acquisition,midpoint!=nil);
    if (generated && !midpoint)
        traceMidpoint(eligibleMidpoint ? FXFGMidpointDrawableUnavailable : FXFGMidpointExpiredBeforeDrawable, deadline);
    // In image mode, never hold an unsubmitted midpoint while waiting for the
    // endpoint drawable. A ready midpoint can otherwise expire in nextDrawable.
    const char *image=getenv("PROTON_FX_FXFG_IMAGE");
    BOOL imageMode=image && !strcmp(image,"1") && realAt>0;
    id<CAMetalDrawable> reusedReal=nil;
    // Do not return to stale absolute targets after a fixed number of
    // submissions. Reserve consecutive slots from the queued endpoint. Use
    // a positive display receipt only for that exact predecessor and never
    // accumulate successive display phase errors into the clock.
    const uint64_t ordinal=++_ordinal;
    const BOOL recovering=_lateOrdinal && imageMode && interval>0;
    BOOL caughtUp=NO;
    if (recovering) {
        const double tick=interval/2;
        double anchor=_lastImageEndpointAt;
        BOOL pending;
        @synchronized(self) {
            pending=_shownOrdinal!=ordinal-1;
            if (!pending) anchor=fmax(anchor,_shownAt);
        }
        // For at most two acquisitions the triple buffer can still contain
        // pre-recovery work. Allow two occupied slots plus half a refresh
        // for phase uncertainty. Never add the margin to the queued target.
        // Return to source time only with one full refresh of lead. A
        // near-due absolute target can otherwise coincide with its endpoint.
        double slots=pending && ordinal-_lateOrdinal<=2 ? 2.5 : 0;
        anchor=fmax(anchor,CACurrentMediaTime()+slots*tick);
        const double floor=anchor+tick;
        fxfg_trace_event(producer,"recovery_floor",floor,generatedAt);
        // A nominal target alone cannot retire recovery while the prior
        // original is still unconfirmed. Keep its absolute target when safe.
        if (midpoint && generatedAt>=floor) caughtUp=!pending;
        else if (midpoint) {
            generatedAt=floor;
            realAt=generatedAt+tick;
        } else realAt=fmax(realAt,floor);
    }
    if (imageMode && midpoint && deadline>0 && CACurrentMediaTime()>=deadline) {
        traceMidpoint(FXFGMidpointExpiredAfterDrawable,deadline);
        reusedReal=midpoint; midpoint=nil; generated=nil;
    }
    __block id<MTLCommandBuffer> submittedMidpoint=nil;
    void (^submitMidpoint)(void)=^{
        if (midpoint && (deadline == 0 || CACurrentMediaTime() < deadline)) {
            id<MTLCommandBuffer> cb=[self->_queue commandBuffer];
            fxfg_trace_inherit(producer,cb);
            if ([self encode:generated into:midpoint buffer:cb] && (!authorize || authorize()) &&
                (deadline == 0 || CACurrentMediaTime() < deadline)) {
                submittedMidpoint=cb;
                [midpoint addPresentedHandler:^(id<MTLDrawable> drawable) {
                    feedback(YES,drawable.presentedTime);
                }];
                if (realAt>0) [cb presentDrawable:midpoint atTime:generatedAt];
                else [cb presentDrawable:midpoint afterMinimumDuration:interval/2];
                fxfg_trace_event(cb,"midpoint_commit",generatedAt,deadline);
                [cb commit];
                traceMidpoint(FXFGMidpointSubmitted,deadline);
            } else traceMidpoint(FXFGMidpointCopyOrDeadline,deadline);
        } else if (midpoint) traceMidpoint(FXFGMidpointExpiredAfterDrawable,deadline);
    };
    if (imageMode) {
        submitMidpoint();
        // Failed/expired interpolation leaves the first acquired drawable useful
        // for the original. Do not acquire a second drawable just to discard one.
        if (midpoint && !submittedMidpoint) reusedReal=midpoint;
    }
    fxfg_trace_event(producer,"drawable_real_begin",deadline,realAt);
    acquisition=CACurrentMediaTime();
    id<CAMetalDrawable> realDrawable=reusedReal ?: [layer nextDrawable];
    double waited=CACurrentMediaTime()-acquisition; (void)waited;
    fxfg_trace_event(producer,"drawable_real_end",waited,realDrawable!=nil);
    id<MTLCommandBuffer> realBuffer=[_queue commandBuffer];
    fxfg_trace_inherit(producer,realBuffer);
    if (![self encode:real into:realDrawable buffer:realBuffer]) {
        // An early midpoint owns the source loan until its GPU copy drains.
        if (submittedMidpoint) [submittedMidpoint waitUntilCompleted];
        return NO;
    }
    if (!imageMode) submitMidpoint();
    if (!submittedMidpoint) generated=nil;
    __weak FXFGPresenter *weakOwner=self;
    [realDrawable addPresentedHandler:^(id<MTLDrawable> drawable) {
        double at=drawable.presentedTime;
        FXFGPresenter *owner=weakOwner;
        if (imageMode && owner && isfinite(at) && at>0) {
            @synchronized(owner) {
                if (ordinal>owner->_shownOrdinal && at>owner->_shownAt) {
                    owner->_shownOrdinal=ordinal;
                    owner->_shownAt=at;
                }
            }
        }
        feedback(NO, at);
    }];
    const double now = CACurrentMediaTime();
    // Without a midpoint there is no reason to reserve a display slot for it.
    // Keep the planned deadline if an earlier original is still scheduled:
    // a fresh ASAP presentation must not overtake a waiting original.
    const double endpoint = imageMode && !submittedMidpoint && _lastImageEndpointAt <= now ? 0 : realAt;
    if (imageMode) _lastImageEndpointAt = endpoint;
    // A blocked second drawable can leave both presents due immediately.
    // Keep one display interval between the submitted pair in this case.
    const BOOL latePair = imageMode && submittedMidpoint && endpoint <= now && interval > 0;
    if (latePair) {
        _lateOrdinal=ordinal;
        _lastImageEndpointAt=now+interval;
        [realBuffer presentDrawable:realDrawable afterMinimumDuration:interval / 2];
    } else if (realAt > 0) {
        if (caughtUp && submittedMidpoint) _lateOrdinal=0;
        if (endpoint > now)
            [realBuffer presentDrawable:realDrawable atTime:endpoint];
        else
            [realBuffer presentDrawable:realDrawable];
    } else if (interval > 0)
        [realBuffer presentDrawable:realDrawable afterMinimumDuration:generated ? interval / 2 : interval];
    else
        [realBuffer presentDrawable:realDrawable];
    fxfg_trace_event(realBuffer,"real_commit",endpoint,latePair ? interval / 2 : 0);
    [realBuffer commit];
    [realBuffer waitUntilCompleted];
#ifdef FXFG_HOST
    if (submittedMidpoint)
        fxfg_trace_event(submittedMidpoint,"midpoint_gpu_done",submittedMidpoint.GPUStartTime,submittedMidpoint.GPUEndTime);
#endif
    fxfg_trace_event(realBuffer,"present_gpu_done",realBuffer.GPUStartTime,realBuffer.GPUEndTime);
    return realBuffer.status == MTLCommandBufferStatusCompleted &&
           (!submittedMidpoint || submittedMidpoint.status == MTLCommandBufferStatusCompleted);
}
@end
