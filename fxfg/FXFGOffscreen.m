#import "FXFGSessionReceipts.h"
#import "FXFGOffscreen.h"
#import "FXFGNativeFixture.h"
#import "FXFGImageInput.h"
#include "FXFGImageFlight.h"
#import "FXFGTrace.h"
#import <QuartzCore/QuartzCore.h>
#import "FXFGControl.h"
#import "FXFGPresenter.h"
#import "FXFGTemporalInput.h"
#import <objc/runtime.h>
#include "FXFGHistory.h"
#include <math.h>
#include <stdatomic.h>
#include <stdio.h>
#include <unistd.h>

@implementation FXFGOffscreenScene
@end

static atomic_uint_fast64_t nextGeneration = 1;

// Opt-in fixture diagnostics. Report each boundary at most once per executor;
// do not log resource identities, raw handles or any scene data.
typedef enum {
    FXFGTraceStockAcquire, FXFGTraceRejectedLayer, FXFGTraceOffscreenAcquire,
    FXFGTraceStockSubmit, FXFGTraceOffscreenSubmit, FXFGTraceFixtureSize,
    FXFGTraceFixtureInitFailed, FXFGTraceFixtureEnter
} FXFGFixtureTraceStage;

static void fixtureTrace(FXFGFixtureTraceStage stage, const char *label,
                         double width, double height, unsigned format,
                         BOOL hidden, BOOL attached, BOOL framebufferOnly, BOOL transaction) {
    static dispatch_once_t once;
    static BOOL enabled;
    static atomic_uint seen;
    dispatch_once(&once, ^{
        const char *value = getenv("PROTON_FX_FXFG_FIXTURE_TRACE");
        enabled = value && !strcmp(value, "1");
    });
    if (!enabled) return;
    unsigned mask = 1u << stage;
    if (atomic_load_explicit(&seen, memory_order_relaxed) & mask) return;
    if (atomic_fetch_or_explicit(&seen, mask, memory_order_relaxed) & mask) return;
    fprintf(stderr, "FXFG_FIXTURE_TRACE %s size=%.0fx%.0f format=%u hidden=%d attached=%d framebuffer_only=%d transaction=%d\n",
        label, width, height, format, !!hidden, !!attached, !!framebufferOnly, !!transaction);
}


// Once per outcome, with no private frame data or resource handles.
static void fixtureDecisionTrace(BOOL hasScene, BOOL hasPrevious, BOOL sameQueue,
                                 NSUInteger bufferStatus, FXFGDisposition decision, BOOL generated) {
    static dispatch_once_t once;
    static BOOL enabled;
    static atomic_uint seen;
    dispatch_once(&once, ^{
        const char *value = getenv("PROTON_FX_FXFG_FIXTURE_TRACE");
        enabled = value && !strcmp(value, "1");
    });
    if (!enabled) return;
    unsigned stage = generated ? 9 : !hasScene ? (hasPrevious ? 8 : 7) : (unsigned)decision;
    unsigned mask = 1u << stage;
    if (atomic_load_explicit(&seen, memory_order_relaxed) & mask) return;
    if (atomic_fetch_or_explicit(&seen, mask, memory_order_relaxed) & mask) return;
    fprintf(stderr, "FXFG_FIXTURE_DECISION scene=%d history=%d queue=%d cb_status=%lu decision=%u output=%d\n",
        !!hasScene, !!hasPrevious, !!sameQueue, (unsigned long)bufferStatus, (unsigned)decision, !!generated);
}

@interface FXFGOffscreenLayer : NSObject {
@public
    FXFGColorHistory history;
}
@property(nonatomic, strong) dispatch_semaphore_t slot;
@property(nonatomic, strong) NSArray<id<MTLTexture>> *textures;
@property(nonatomic, strong) FXFGPresenter *presenter;
@property(nonatomic, strong) id<MTLCommandQueue> lastQueue;
@property(nonatomic, strong) id input;
@property(nonatomic, strong) id<MTLLibrary> inputLibrary;
@property(nonatomic, strong) FXFGNativeFixture *fixture;
@property(nonatomic) BOOL fixtureUnavailable;
@property(nonatomic,strong) FXFGImageInput *image API_AVAILABLE(macos(26.0));
@property(nonatomic, strong) dispatch_group_t imagePreparation;
@property(nonatomic, strong) id<MTLCommandQueue> imageQueue;
@property(nonatomic) double imageClock;
@property(nonatomic,weak) CAMetalLayer *layer;
@property(nonatomic) NSUInteger inputDepthWidth, inputDepthHeight;
@property(nonatomic) BOOL failed;
@property(nonatomic) uint64_t generation, epoch, admission;
@end
@implementation FXFGOffscreenLayer
@end

static void revokeFlight(FXFGOffscreenLayer *state, const char *reason) {
    if (fxfg_session_fail_admission(state.admission)) fxfg_trace_dump(reason);
}

@interface FXFGOffscreenTarget : NSObject
@property(nonatomic, readonly) id<MTLTexture> texture;
@property(nonatomic, strong) FXFGOffscreenLayer *owner;
@property(nonatomic) FXFGColorLoan loan;
@property(nonatomic) BOOL submitted;
- (void)returnSlot:(BOOL)completed;
@end
@implementation FXFGOffscreenTarget
- (id<MTLTexture>)texture { return _owner.textures[_loan.slot]; }
- (void)returnSlot:(BOOL)completed {
    @synchronized(self) {
        if (!_owner) return;
        FXFGOffscreenLayer *owner = _owner;
        _owner = nil;
        if (!fxfg_history_finish(&owner->history, _loan, completed)) {
            owner.failed = YES;
            revokeFlight(owner, "offscreen_loan_invalid");
        }
        dispatch_semaphore_signal(owner.slot);
    }
}
- (void)dealloc { [self returnSlot:NO]; }
@end

static BOOL hasAdmission(FXFGOffscreenLayer *state) {
    return state.admission && state.epoch == fxfg_offscreen_epoch() &&
           state.admission == fxfg_session_admission_sequence(state.layer);
}

static FXFGTextureStamp stamp(FXFGOffscreenTarget *t, bool previous) {
    FXFGOffscreenLayer *s = t.owner;
    FXFGColorLoan l = t.loan;
    if (!s || (previous && !l.hasPrevious)) return (FXFGTextureStamp){0};
    unsigned index = previous ? 1-l.slot : l.slot;
    id<MTLTexture> tex = s.textures[index];
    // Tokens are local to this tracked layer generation; allocation identity
    // is stable per slot. Distinguish the actual earlier frame by its serial.
    return (FXFGTextureStamp){{s.generation,s.generation,s.generation,s.generation},
        l.serial-(previous ? 1 : 0),index+1,(uint32_t)tex.width,(uint32_t)tex.height};
}

static bool sameStamp(FXFGTextureStamp a, FXFGTextureStamp b) {
    return a.stream.context==b.stream.context && a.stream.swapchain==b.stream.swapchain &&
        a.stream.layer==b.stream.layer && a.stream.generation==b.stream.generation &&
        a.frame==b.frame && a.allocation==b.allocation && a.width==b.width && a.height==b.height;
}

BOOL fxfg_offscreen_colors(id object, FXFGOffscreenColors *colors) {
    if (!colors || ![object isKindOfClass:FXFGOffscreenTarget.class]) return NO;
    FXFGOffscreenTarget *t = object;
    @synchronized(t) {
        if (!t.owner || t.submitted) return NO;
        *colors = (FXFGOffscreenColors){.previousColor=stamp(t,true),.currentColor=stamp(t,false)};
        return YES;
    }
}

id fxfg_offscreen_acquire(CAMetalLayer *layer, BOOL *handled) {
    fxfg_observe_acquire_call();
    static char key;
    if (!objc_getAssociatedObject(layer, &key) && !fxfg_offscreen_requested()) {
        fixtureTrace(FXFGTraceStockAcquire, "stock_acquire", 0, 0, 0, NO, NO, NO, NO);
        return nil;
    }
    @synchronized(layer) {
        FXFGOffscreenLayer *state = objc_getAssociatedObject(layer, &key);
        if (state && dispatch_semaphore_wait(state.slot, dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC))) {
            // Revoke the experiment without racing the old owned loan.
            revokeFlight(state, "offscreen_loan_timeout");
            *handled = YES;
            return nil;
        }
        CGSize size = layer.drawableSize;
        uint64_t epoch = fxfg_offscreen_layer_epoch(layer);
        uint64_t admission = epoch ? fxfg_session_admission_sequence(layer) : 0;
        const char *imageMode = getenv("PROTON_FX_FXFG_IMAGE");
        const BOOL imageExtentUnsupported = admission && imageMode && !strcmp(imageMode,"1") &&
            !((size.width == 1920 && size.height == 1080) ||
              (size.width == 2560 && size.height == 1440 && fxfg_image_extent_supported(2560,1440)));
        if (imageExtentUnsupported) fxfg_image_record_fallback(FXFGImageUnsupported);
        BOOL eligible = admission && !imageExtentUnsupported && !layer.hidden && layer.superlayer &&
            !layer.framebufferOnly && !layer.presentsWithTransaction &&
            isfinite(size.width) && isfinite(size.height) && size.width >= 1 && size.height >= 1 &&
            size.width <= 8192 && size.height <= 8192;
        id<MTLTexture> first = state.textures.firstObject;
        if (!state && !eligible) {
            fixtureTrace(FXFGTraceRejectedLayer, "rejected_layer", size.width, size.height, (unsigned)layer.pixelFormat,
                layer.hidden, layer.superlayer != nil, layer.framebufferOnly, layer.presentsWithTransaction);
            return nil;
        }
        if (state && (!eligible || state.epoch != epoch || state.admission != admission || state.failed ||
                      first.width != size.width || first.height != size.height ||
                      first.pixelFormat != layer.pixelFormat || first.device != layer.device)) {
            // Loan return orders GPU copies, not the last scheduled presentation.
            if (!epoch && !state.failed && state.imageClock && imageMode && !strcmp(imageMode,"1"))
                [FXFGPresenter beginHandoff:layer];
            // Loan returned only after both producer and presenter cease using the generation.
            [state.presenter stopAndDrain:^{}];
            objc_setAssociatedObject(layer, &key, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            return nil;
        }
        if (!state) {
            [FXFGPresenter endHandoff:layer];
            FXFGPresenter *presenter = [[FXFGPresenter alloc] initWithLayer:layer];
            if (!presenter) return nil;
            MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:layer.pixelFormat
                width:(NSUInteger)size.width height:(NSUInteger)size.height mipmapped:NO];
            desc.storageMode = MTLStorageModePrivate;
            desc.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
            desc.hazardTrackingMode = MTLHazardTrackingModeTracked;
            id<MTLTexture> a = [layer.device newTextureWithDescriptor:desc];
            id<MTLTexture> b = [layer.device newTextureWithDescriptor:desc];
            if (!a || !b || a == b) return nil;
            state = [FXFGOffscreenLayer new];
            state.slot = dispatch_semaphore_create(0);
            state.textures = @[a,b];
            state.presenter = presenter;
            state.epoch = epoch;
            state.admission = admission;
            state.layer=layer;
            state.generation = atomic_fetch_add_explicit(&nextGeneration, 1, memory_order_relaxed);
            objc_setAssociatedObject(layer, &key, state, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
        FXFGColorLoan loan;
        if (!fxfg_history_borrow(&state->history, &loan)) {
            [state.presenter stopAndDrain:^{}];
            objc_setAssociatedObject(layer, &key, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            return nil;
        }
        FXFGOffscreenTarget *target = [FXFGOffscreenTarget new];
        target.owner = state;
        target.loan = loan;
        *handled = YES;
        fixtureTrace(FXFGTraceOffscreenAcquire, "offscreen_acquire", size.width, size.height,
            (unsigned)layer.pixelFormat, NO, YES, NO, NO);
        return target;
    }
}

static id<MTLTexture> encodeScene(FXFGOffscreenTarget *t, id<MTLCommandBuffer> buffer,
    FXFGOffscreenScene *scene, FXFGFrameDecision *decision) API_AVAILABLE(macos(26.0)) {
    FXFGOffscreenLayer *state = t.owner;
    FXFGTemporalInput *input = state.input;
    if (!scene || !t.loan.hasPrevious || state.lastQueue != buffer.commandQueue ||
        !hasAdmission(state) || buffer.status != MTLCommandBufferStatusNotEnqueued) {
        [input reset];
        return nil;
    }
    FXFGSceneInterval interval = scene.interval;
    if (!sameStamp(interval.previousColor,stamp(t,true)) ||
        !sameStamp(interval.currentColor,stamp(t,false)) ||
        interval.orderedQueue != (uint64_t)(uintptr_t)(__bridge void *)buffer.commandQueue ||
        !isfinite(interval.sampleDelta) || interval.sampleDelta <= 0 ||
        !isfinite(interval.readyAt) || fabs(CACurrentMediaTime()-interval.readyAt) > .020) {
        [input reset];
        return nil;
    }
    interval.readyAt = CACurrentMediaTime();
    const BOOL wantsFlow = scene.route == FXFGInputFGMetal;
    // The M4 Pro periodic-field witness found severe ambiguous vectors even
    // with the right sign, units, and texture format. Keep in-place FG-Metal
    // experimental until an independently calibrated confidence gate exists.
    // A proven external field still enters via FXFGInputCalibratedExternal.
    if (wantsFlow && !scene.fixture) {
        [input reset];
        return nil;
    }
    id<MTLLibrary> library = wantsFlow ? scene.estimatorLibrary : nil;
    if (!input || state.inputLibrary != library || state.inputDepthWidth != scene.depth.width ||
        state.inputDepthHeight != scene.depth.height) {
        FXFGOpticalFlow *flow = nil;
        if (wantsFlow) {
            if (!library || !scene.depth) { [input reset]; return nil; }
            flow = [[FXFGOpticalFlow alloc] initWithLibrary:library queue:buffer.commandQueue
                colorSize:MTLSizeMake(t.texture.width,t.texture.height,1)
                depthSize:MTLSizeMake(scene.depth.width,scene.depth.height,1) error:NULL];
            if (!flow) { [input reset]; return nil; }
        }
        input = [[FXFGTemporalInput alloc] initWithEstimator:flow];
        state.input = input; state.inputLibrary = library;
        state.inputDepthWidth = scene.depth.width; state.inputDepthHeight = scene.depth.height;
    }
    return [input offerOn:buffer previous:state.textures[1-t.loan.slot] current:t.texture
                 depth:scene.depth suppliedMotion:scene.motion interval:&interval binding:scene.binding
                 route:scene.route motionAllocation:UINT64_MAX decision:decision];
}

BOOL fxfg_offscreen_submit_scene(id object, id<MTLCommandBuffer> buffer, double duration,
                                 FXFGOffscreenScene *scene) {
    if (![object isKindOfClass:FXFGOffscreenTarget.class]) {
        fixtureTrace(FXFGTraceStockSubmit, "stock_submit", 0, 0, 0, NO, NO, NO, NO);
        return NO;
    }
    FXFGOffscreenTarget *target = object;
    FXFGOffscreenLayer *state;
    @synchronized(target) {
        if (target.submitted || !target.owner) return YES; // not a vendor drawable
        target.submitted = YES;
        state = target.owner;
    }
    if (!buffer) {
        state.failed = YES;
        revokeFlight(state, "offscreen_missing_producer");
        [target returnSlot:NO];
        return YES;
    }
    const FXFGSessionFrame streamFrame = fxfg_session_frame(state.layer);
    if (streamFrame.layer) [buffer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        if (done.status == MTLCommandBufferStatusCompleted)
            fxfg_session_receipt(streamFrame,"render",done.GPUEndTime);
    }];
    fxfg_trace_source(buffer,state.layer,"source_begin");
    fxfg_trace_event(buffer,"source_submit",target.loan.slot,1);
    [buffer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        fxfg_trace_event(done,"source_gpu_done",done.GPUStartTime,done.GPUEndTime);
    }];
    id<MTLTexture> real = target.texture;
    const char *imageMode=getenv("PROTON_FX_FXFG_IMAGE");
    if (@available(macOS 26.0,*)) if (imageMode && !strcmp(imageMode,"1") && !scene &&
        hasAdmission(state) && target.loan.hasPrevious && fxfg_image_extent_supported(real.width,real.height)) {
        // Pipeline compilation and VT setup may span multiple source frames.
        // The loan owner polls readiness without waiting or reading a partial input.
        id<MTLCommandQueue> queue = buffer.commandQueue;
        if (!state.imagePreparation) {
            state.imageQueue = queue;
            state.imagePreparation = dispatch_group_create();
            fxfg_trace_event(buffer,"image_prepare_begin",0,0);
            dispatch_group_async(state.imagePreparation, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
                @autoreleasepool {
                    if (hasAdmission(state))
                        state.image = [[FXFGImageInput alloc] initWithQueue:queue color:real preparation:state.imagePreparation];
                }
            });
        }
        FXFGImageInput *image = nil;
        if (dispatch_group_wait(state.imagePreparation, DISPATCH_TIME_NOW) == 0 && hasAdmission(state)) {
            if (!state.image || state.imageQueue != queue) {
                fxfg_image_record_fallback(FXFGImageUnsupported);
                revokeFlight(state, "image_prepare_failed_or_queue_changed");
            } else {
                image = state.image;
                if (!state.imageClock) fxfg_trace_event(buffer,"image_prepare_ready",0,0);
            }
        }
        const double dt=1.0/60.0, now=CACurrentMediaTime();
        // A refused/busy offer never advances the timing cursor.
        const FXFGImagePlayout plan = fxfg_image_playout(now, state.imageClock, dt,
                                                       real.width == 1920 && real.height == 1080);
        const double realAt = plan.original, midpoint = plan.midpoint, submitBy = plan.submitBy;
        const uint64_t epoch=state.epoch;
        BOOL staged=[image encodeOn:buffer previous:state.textures[1-target.loan.slot] current:real
            pair:(FXFGOffscreenColors){stamp(target,true),stamp(target,false)} deadline:midpoint
            authorized:^BOOL{ return hasAdmission(state); }
            completion:^(id<MTLCommandBuffer> cb,id<MTLTexture> generated) {
                if (!cb || buffer.status!=MTLCommandBufferStatusCompleted) {
                    fxfg_image_record_fallback(FXFGImageSourceFailed);
                    revokeFlight(state, "offscreen_producer_failed");
                    if (!cb) { state.failed=YES; [target returnSlot:NO]; return; }
                    [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
                        (void)done; state.failed=YES; [target returnSlot:NO];
                    }];
                    return;
                }
                if (!hasAdmission(state)) generated=nil;
                fxfg_offscreen_record_request(epoch);
                BOOL accepted=[state.presenter offerReal:real generated:generated after:cb frameInterval:dt
                    latestGeneratedAt:generated ? submitBy : 0 generatedTargetAt:generated ? midpoint : 0 realTargetAt:realAt
                    authorizeGenerated:^BOOL{ return hasAdmission(state); } feedback:^(BOOL mid,double time) {
                        fxfg_trace_event(buffer,mid ? "generated_feedback" : "real_feedback",time,mid ? midpoint : realAt);
                        fxfg_session_receipt(streamFrame,mid ? "generated" : "real",time);
                        if(time>0 && isfinite(time)) {
                            fxfg_offscreen_record_feedback(epoch,mid,NO,time);
                        }
                    } completion:^(BOOL rendered) {
                        if (!rendered) {
                            fxfg_image_record_fallback(FXFGImagePresentFailed);
                            revokeFlight(state, "offscreen_presentation_failed");
                        }
                        state.failed=!rendered; state.lastQueue=rendered ? buffer.commandQueue : nil;
                        fxfg_trace_event(buffer,"loan_return",rendered,0);
                        [target returnSlot:rendered];
                    }];
                if (!accepted) revokeFlight(state, "offscreen_presenter_rejected");
                if (!accepted) [cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
                    (void)done; state.failed=YES; [target returnSlot:NO];
                }];
            }];
        fxfg_trace_event(buffer,staged ? "motion_admitted" : "motion_refused",realAt,midpoint);
        if (staged) { state.imageClock=realAt; return YES; }
    }
#ifdef FXFG_NATIVE_CONTROLLED_FIXTURE
    const char *mode = getenv("PROTON_FX_FXFG_FIXTURE_RATE");
#else
    const char *mode = NULL; // shipping hosts never accept an environment-only fixture
#endif
    const unsigned rate = !mode ? 0 : !strcmp(mode,"30") ? 30 : !strcmp(mode,"60") ? 60 : 0;
    fixtureTrace(FXFGTraceOffscreenSubmit, "offscreen_submit", real.width, real.height,
        (unsigned)real.pixelFormat, NO, YES, NO, NO);
    if (rate && !scene && (real.width != 1920 || real.height != 1080))
        fixtureTrace(FXFGTraceFixtureSize, "fixture_extent_mismatch", real.width, real.height,
            (unsigned)real.pixelFormat, NO, YES, NO, NO);
    BOOL fixture = NO;
    CFTimeInterval fixtureRealAt = 0;
    if (@available(macOS 26.0,*)) fixture = rate && !scene && real.width == 1920 &&
        real.height == 1080 && hasAdmission(state);
    if (fixture) {
        if (!state.fixture && !state.fixtureUnavailable) {
            state.fixture = [[FXFGNativeFixture alloc] initWithColor:real];
            state.fixtureUnavailable = state.fixture == nil;
        }
        fixtureTrace(state.fixture ? FXFGTraceFixtureEnter : FXFGTraceFixtureInitFailed,
            state.fixture ? "fixture_enter" : "fixture_init_failed", real.width, real.height,
            (unsigned)real.pixelFormat, NO, YES, NO, NO);
        scene = [state.fixture encodeOn:buffer color:real
            pair:(FXFGOffscreenColors){.previousColor=stamp(target,true),.currentColor=stamp(target,false)}
            rate:rate realTargetAt:&fixtureRealAt];
    }
    if (scene.fixture && !fixture) scene = nil;
    FXFGOffscreenScene *retainedScene = scene;
    uint64_t frame = target.loan.serial;
    uint64_t epoch = state.epoch, generation = state.generation;
    if (state.lastQueue && state.lastQueue != buffer.commandQueue) {
        if (@available(macOS 26.0,*)) [(FXFGTemporalInput *)state.input reset];
        state.input = nil;
    }
    FXFGFrameDecision decision = {.disposition=FXFGStockMissingProvenance};
    id<MTLTexture> generated = nil;
    if (@available(macOS 26.0,*)) generated = encodeScene(target,buffer,scene,&decision);
    if (fixture) fixtureDecisionTrace(scene != nil, target.loan.hasPrevious,
        state.lastQueue == buffer.commandQueue, buffer.status, decision.disposition, generated != nil);
    // Preserve actual render interval evidence in the input pack. The FX minimum
    // duration is only the stock scheduling interval, not a camera time source.
    double interval = fixture ? 1.0/rate : generated
        ? scene.interval.currentPresentation-scene.interval.previousPresentation : duration;
    FXFGNativeFixture *clock = fixture ? state.fixture : nil;
    const double timingAdvance = fixtureRealAt > 0 ? [clock timingAdvance] : 0;
    const double realAt = fixture ? fixtureRealAt - timingAdvance : generated ? decision.realAt : 0;
    const double generatedAt = generated ? decision.generatedAt - timingAdvance : 0;
    // Acquisition jitter can cross the requested time while the actual
    // refresh still has budget for the copy. Retain a guard before scanout.
    const double deadline = generated ? decision.generatedAt + timingAdvance / 2 : 0;
    fxfg_offscreen_record_request(epoch);
    BOOL accepted = [state.presenter offerReal:real generated:generated after:buffer
        frameInterval:interval latestGeneratedAt:deadline generatedTargetAt:generatedAt realTargetAt:realAt
        authorizeGenerated:^BOOL{ return hasAdmission(state); } feedback:^(BOOL midpoint, CFTimeInterval time) {
            fxfg_session_receipt(streamFrame, midpoint ? "generated" : "real", time);
            fxfg_offscreen_record_feedback(epoch, midpoint, fixture, time);
            if (fixture) {
                if (!midpoint && epoch == fxfg_offscreen_epoch())
                    [clock observeRealPresentedAt:time requestedAt:realAt];
                fprintf(stderr, "FXFG_RECEIPT fixture-%d-%u-%llu,%llu,%s,%.9f\n",
                    getpid(),rate,(unsigned long long)generation,(unsigned long long)frame,
                    midpoint ? "generated" : "real",time);
            }
            else if (getenv("WMTR_PRESENT_TRACE")) fprintf(stderr,
                "FXFG_OFFSCREEN %llu,%llu,%s,%.9f\n",(unsigned long long)generation,
                (unsigned long long)frame,midpoint ? "generated" : "real",time);
        } completion:^(BOOL rendered) {
            (void)retainedScene; // keep depth, motion and any CV/IOSurface owner until GPU drain
            if (@available(macOS 26.0,*)) {
                FXFGTemporalInput *input = state.input;
                [input finishProducer:buffer rendered:rendered];
                if (!rendered) [input reset];
            }
            if (!rendered) revokeFlight(state, "offscreen_presentation_failed");
            state.failed = !rendered;
            state.lastQueue = rendered ? buffer.commandQueue : nil;
            fxfg_trace_event(buffer,"loan_return",rendered,0);
            [target returnSlot:rendered];
        }];
    if (!accepted) {
        revokeFlight(state, "offscreen_presenter_rejected");
        [buffer addCompletedHandler:^(id<MTLCommandBuffer> done) {
            (void)retainedScene;
            if (@available(macOS 26.0,*)) {
                FXFGTemporalInput *input = state.input;
                [input finishProducer:done rendered:NO];
                [input reset];
            }
            state.failed = YES; state.lastQueue = nil;
            [target returnSlot:NO];
        }];
    }
    return YES;
}

BOOL fxfg_offscreen_submit(id object, id<MTLCommandBuffer> buffer, double duration) {
    return fxfg_offscreen_submit_scene(object,buffer,duration,nil);
}
