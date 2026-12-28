#import "FXFGSessionReceipts.h"
#import "FXFGControl.h"
#import "FXFGVendor.h"
#import "FXFGPresenter.h"
#import "FXFGTrace.h"
#import "FXFGTraceStall.h"
#import <Foundation/Foundation.h>
#import <MetalFX/MetalFX.h>
#include <fcntl.h>
#include <math.h>
#include <stdatomic.h>
#include <sys/stat.h>
#include <unistd.h>
#include <limits.h>

// Odd epochs are enabled. A late drawable callback cannot count in a subsequent enabled session.
static atomic_uint_fast64_t requestEpoch;
static atomic_uint_fast64_t sourceSubmissions, realPresented, temporalCalls, adopted, declined;
static atomic_bool acquiredMode, offscreenMode, fixtureTrace;
static atomic_uint_fast64_t tracedAcquireCalls, tracedStockSubmissions;
static atomic_uint_fast64_t tracedStockCallbacks, tracedStockPositive;

void fxfg_observe_acquire_call(void) {
    if (atomic_load_explicit(&fixtureTrace, memory_order_relaxed) &&
        (atomic_load_explicit(&requestEpoch, memory_order_relaxed) & 1))
        atomic_fetch_add_explicit(&tracedAcquireCalls, 1, memory_order_relaxed);
}
static atomic_uint_fast64_t gameMidpoints, fixtureMidpoints, imageMidpoints;

static atomic_uint_fast64_t imageFallbacks[FXFGImageFallbackCount];
static atomic_uint lastImageFallback;
void fxfg_image_record_fallback(FXFGImageFallback reason) {
    if (reason >= FXFGImageFallbackCount) return;
    atomic_fetch_add_explicit(&imageFallbacks[reason], 1, memory_order_relaxed);
    atomic_store_explicit(&lastImageFallback, reason, memory_order_relaxed);
}
static NSArray<NSString *> *imageFallbackLabels(void) {
    return @[@"motion_busy", @"motion_timeout_or_missing", @"scene_cut", @"source_gpu_failed",
             @"encode_failed", @"present_failed", @"present_deadline_missed", @"unsupported_extent_or_format"];
}

BOOL fxfg_experiment_requested(void) {
    return (atomic_load_explicit(&requestEpoch, memory_order_relaxed) & 1) != 0;
}

uint64_t fxfg_offscreen_epoch(void) {
    const uint64_t epoch = atomic_load_explicit(&requestEpoch, memory_order_relaxed);
    return atomic_load_explicit(&offscreenMode, memory_order_relaxed) && (epoch & 1) ? epoch : 0;
}

uint64_t fxfg_offscreen_layer_epoch(CAMetalLayer *layer) {
    uint64_t epoch = fxfg_offscreen_epoch();
    return epoch && fxfg_session_authorized(layer) ? epoch : 0;
}

void fxfg_offscreen_record_request(uint64_t epoch) {
    if (epoch && epoch == fxfg_offscreen_epoch())
        atomic_fetch_add_explicit(&sourceSubmissions, 1, memory_order_relaxed);
}

void fxfg_offscreen_record_feedback(uint64_t epoch, BOOL midpoint, BOOL fixture, CFTimeInterval time) {
    if (!isfinite(time) || time <= 0 || !epoch || epoch != fxfg_offscreen_epoch()) return;
    const char *image=getenv("PROTON_FX_FXFG_IMAGE");
    atomic_uint_fast64_t *target = midpoint ? (fixture ? &fixtureMidpoints : image && !strcmp(image,"1") ? &imageMidpoints : &gameMidpoints) : &realPresented;
    atomic_fetch_add_explicit(target, 1, memory_order_relaxed);
}

BOOL fxfg_offscreen_requested(void) {
    return fxfg_offscreen_epoch() != 0;
}
static atomic_uint_fast64_t acquiredCallbacks, acquiredShown, stockCallbacks, stockShown;

BOOL fxfg_try_acquired_present(id<MTLCommandBuffer> buffer, id<CAMetalDrawable> drawable,
                               CFTimeInterval duration, BOOL timed) {
    // Pace the direct queue through the finite handoff window. Respect any longer
    // requested duration and let the normal WMTR path handle rejection.
    if (!(atomic_load(&requestEpoch)&1) &&
        (!timed || (isfinite(duration) && duration>=0))) {
        if ([FXFGPresenter scheduleHandoff:drawable on:buffer
            minimumDuration:timed ? fmax(duration,1./120) : 1./120]) return YES;
    }
    if (!atomic_load_explicit(&acquiredMode, memory_order_relaxed) ||
        !(atomic_load_explicit(&requestEpoch, memory_order_relaxed) & 1) ||
        !fxfg_session_authorized(drawable.layer)) return NO;
    BOOL accepted = [FXFGPresenter scheduleAcquiredReal:drawable on:buffer minimumDuration:duration timed:timed];
    atomic_fetch_add_explicit(accepted ? &adopted : &declined, 1, memory_order_relaxed);
    return accepted;
}

void fxfg_observe_temporal_scale(void) {
    if (atomic_load_explicit(&requestEpoch, memory_order_relaxed) & 1)
        atomic_fetch_add_explicit(&temporalCalls, 1, memory_order_relaxed);
}

void fxfg_observe_present(id<CAMetalDrawable> drawable, BOOL acquired, id<MTLCommandBuffer> buffer) {
    uint64_t epoch = atomic_load_explicit(&requestEpoch, memory_order_relaxed);
    const char *imageMode = getenv("PROTON_FX_FXFG_IMAGE");
    BOOL image = imageMode && !strcmp(imageMode,"1");
    BOOL diagnostic = atomic_load_explicit(&acquiredMode, memory_order_relaxed) || image;
    const FXFGSessionFrame streamFrame = fxfg_session_frame(drawable.layer);
    const BOOL observe = (epoch & 1) || diagnostic;
    if (!streamFrame.layer && !observe) return;
    const BOOL traceStock = !acquired && (epoch & 1) && atomic_load_explicit(&fixtureTrace, memory_order_relaxed);
    if (traceStock) atomic_fetch_add_explicit(&tracedStockSubmissions, 1, memory_order_relaxed);
    if ((epoch & 1) || image) atomic_fetch_add_explicit(&sourceSubmissions, 1, memory_order_relaxed);
    if (observe) {
        fxfg_trace_source(buffer,drawable.layer,"stock_source_submit");
        if (acquired && !(epoch&1)) fxfg_trace_event(buffer,"handoff",0,0);
    }
    id trace=observe ? fxfg_trace_handle(buffer) : nil;
    if (streamFrame.layer || trace) [buffer addCompletedHandler:^(id<MTLCommandBuffer> done) {
        if (streamFrame.layer && done.status == MTLCommandBufferStatusCompleted)
            fxfg_session_receipt(streamFrame,"render",done.GPUEndTime);
        if (trace) fxfg_trace_event(trace,"stock_source_gpu_done",done.GPUStartTime,done.GPUEndTime);
    }];
    // One handler for the authenticated layer and aggregate telemetry. Keep
    // per-frame stderr formatting out of normal passthrough presentation.
    [drawable addPresentedHandler:^(id<MTLDrawable> presented) {
        double time=presented.presentedTime;
        if (streamFrame.layer) fxfg_session_receipt(streamFrame,"real",time);
        if (!observe) return;
        if (trace) fxfg_trace_event(trace,"stock_feedback",time,0);
        BOOL shown = isfinite(time) && time > 0;
        if (image && shown && !trace && getenv("WMTR_PRESENT_TRACE"))
            fprintf(stderr,"FXFG_STOCK_RECEIPT %.9f\n",time);
        if (diagnostic) {
            atomic_fetch_add_explicit(acquired ? &acquiredCallbacks : &stockCallbacks, 1, memory_order_relaxed);
            if (shown)
                atomic_fetch_add_explicit(acquired ? &acquiredShown : &stockShown, 1, memory_order_relaxed);
        }
        const BOOL inEpoch = (epoch & 1) && atomic_load_explicit(&requestEpoch, memory_order_relaxed) == epoch;
        if (traceStock && inEpoch) {
            atomic_fetch_add_explicit(&tracedStockCallbacks, 1, memory_order_relaxed);
            if (shown) atomic_fetch_add_explicit(&tracedStockPositive, 1, memory_order_relaxed);
        }
        if (shown && (inEpoch || (image && atomic_load_explicit(&requestEpoch, memory_order_relaxed) == epoch)))
            atomic_fetch_add_explicit(&realPresented, 1, memory_order_relaxed);
    }];
}

static BOOL enabled(NSString *path) {
    // Requests are published by atomic rename in the private control directory.
    int fd = open(path.fileSystemRepresentation, O_RDONLY | O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return NO;
    struct stat info;
    char mode[3];
    BOOL want = fstat(fd, &info) == 0 && S_ISREG(info.st_mode) && info.st_uid == getuid() &&
                read(fd, mode, sizeof mode) == 2 && mode[0] == '1' && mode[1] == '\n';
    close(fd);
    return want;
}

static uint64_t jsonPositiveInteger(id value) {
    if (![value isKindOfClass:NSNumber.class] || CFGetTypeID((__bridge CFTypeRef)value) == CFBooleanGetTypeID() ||
        CFNumberIsFloatType((__bridge CFNumberRef)value)) return 0;
    if ([value compare:@0] != NSOrderedDescending || [value compare:@(INT64_MAX)] == NSOrderedDescending)
        return 0;
    return [value unsignedLongLongValue];
}

static void readTargetClaim(NSString *path, NSString *workerNonce) {
    int fd = open(path.fileSystemRepresentation, O_RDONLY | O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return;
    struct stat info;
    unsigned char buffer[512];
    ssize_t readBytes = -1;
    if (!fstat(fd, &info) && S_ISREG(info.st_mode) && info.st_uid == getuid() &&
        !(info.st_mode & 077) && info.st_nlink == 1 && info.st_size > 0 && info.st_size < (off_t)sizeof buffer)
        readBytes = read(fd, buffer, (size_t)info.st_size);
    close(fd);
    if (readBytes <= 0 || readBytes != info.st_size) return;
    id raw = [NSJSONSerialization JSONObjectWithData:[NSData dataWithBytes:buffer length:(NSUInteger)readBytes]
                                             options:0 error:nil];
    if (![raw isKindOfClass:NSDictionary.class]) return;
    NSDictionary *claim = raw;
    if (claim.count != (getenv("PROTON_FX_FXFG_SESSION_KEY") ? 6u : 5u) || ![workerNonce isEqual:claim[@"worker_nonce"]] ||
        jsonPositiveInteger(claim[@"schema"]) != 1 || jsonPositiveInteger(claim[@"worker_pid"]) != (uint64_t)getpid())
        return;
    if (claim.count == 6) {
        (void)fxfg_session_admit_tagged(jsonPositiveInteger(claim[@"layer"]),
                                       jsonPositiveInteger(claim[@"receipt_sequence"]), claim[@"session_attach_tag"]);
        return;
    }
    (void)fxfg_session_admit(jsonPositiveInteger(claim[@"layer"]), jsonPositiveInteger(claim[@"receipt_sequence"]));
}

// Private compare1121 only. Snapshot at OFF -> ON, never change a live pipeline.
static atomic_uint compareMode;
unsigned fxfg_compare_mode(void) { return atomic_load(&compareMode); }

// Distinguish a real WMTR ring accepted by this worker from control readiness.
static atomic_bool ringObserved;
void fxfg_control_ring_ready(void) {
    atomic_store_explicit(&ringObserved, YES, memory_order_release);
}

void fxfg_control_start(void) {
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        const char *path = getenv("PROTON_FX_FXFG_CONTROL");
        struct stat info;
        char resolved[PATH_MAX];
        if (!path || path[0] != '/' || !realpath(path, resolved) || strcmp(path, resolved) || lstat(path, &info) || !S_ISDIR(info.st_mode) ||
            info.st_uid != getuid() || (info.st_mode & 077)) return;

        NSString *root = [[NSFileManager defaultManager] stringWithFileSystemRepresentation:path length:strlen(path)];
        const char *candidate=getenv("PROTON_FX_BETA10");
        BOOL compare=candidate && (!strcmp(candidate,"compare1121") || !strcmp(candidate,"repair1121") || !strcmp(candidate,"rebase1121") || !strcmp(candidate,"split1121") || !strcmp(candidate,"tail1121"));
        NSString *requestPath = [root stringByAppendingPathComponent:@"enabled"];
        NSString *statusPath = [root stringByAppendingPathComponent:@"status.json"];
        NSString *claimPath = [root stringByAppendingPathComponent:@"target.json"];
        NSString *workerNonce = NSUUID.UUID.UUIDString.lowercaseString;
        BOOL supported = NO;
        if (@available(macOS 26.0, *)) {
            id<MTLDevice> device = MTLCreateSystemDefaultDevice();
            supported = device && [MTLFXFrameInterpolatorDescriptor supportsDevice:device];
        }

        const char *mode = getenv("PROTON_FX_FXFG_ACQUIRED_REAL");
        atomic_store_explicit(&acquiredMode, mode && strcmp(mode, "1") == 0, memory_order_relaxed);
        const char *offscreen = getenv("PROTON_FX_FXFG_OFFSCREEN_REAL");
        atomic_store_explicit(&offscreenMode, offscreen && strcmp(offscreen, "1") == 0, memory_order_relaxed);
        const char *trace = getenv("PROTON_FX_FXFG_FIXTURE_TRACE");
        const BOOL traceEnabled = trace && strcmp(trace, "1") == 0;
        atomic_store_explicit(&fixtureTrace, traceEnabled, memory_order_relaxed);
        const char *traceScope = getenv("PROTON_FX_FXFG_TRACE_ON_ONLY");
        const BOOL traceOnlyWhileEnabled = traceScope && strcmp(traceScope, "1") == 0;
        static dispatch_source_t timer;
        timer = dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER, 0, 0,
                                       dispatch_queue_create("Proton-FX.FXFG.control", DISPATCH_QUEUE_SERIAL));
        dispatch_source_set_timer(timer, DISPATCH_TIME_NOW, 250 * NSEC_PER_MSEC, 20 * NSEC_PER_MSEC);
        __block CFTimeInterval start = CACurrentMediaTime();
        __block uint64_t lastSource = 0, lastReal = 0, lastTemporal = 0;
        __block uint64_t recentSource = 0, recentReal = 0, recentTemporal = 0;
        __block uint64_t lastGame = 0, lastFixture = 0, recentGame = 0, recentFixture = 0;
        __block uint64_t lastImage = 0, recentImage = 0;
        __block double elapsed = 0;
        __block FXFGTraceStall traceStall = {0};
        dispatch_source_set_event_handler(timer, ^{
            @autoreleasepool {
                BOOL want = enabled(requestPath);
                uint64_t epoch = atomic_load_explicit(&requestEpoch, memory_order_relaxed);
                BOOL wasEnabled = epoch & 1;
                // Validate a fresh target while still OFF; admission alone cannot request generation.
                if (supported && !fxfg_session_admitted()) readTargetClaim(claimPath, workerNonce);
                BOOL admitted = fxfg_session_admitted();
                BOOL shouldEnable = want && supported && admitted;
                if (wasEnabled && !shouldEnable) {
                    if (!want && compare) {
                        // Include the actual transition, without delaying OFF or the present queue.
                        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,300*NSEC_PER_MSEC),
                            dispatch_get_global_queue(QOS_CLASS_UTILITY,0),^{fxfg_trace_dump("control_disabled");});
                    } else fxfg_trace_dump(want ? "target_admission_lost" : "control_disabled");
                }
                if (compare && !wasEnabled && shouldEnable) {
                    BOOL quality=enabled([root stringByAppendingPathComponent:@"quality"]);
                    BOOL audit=enabled([root stringByAppendingPathComponent:@"audit"]);
                    atomic_store(&compareMode, quality ? (audit ? 2 : 1) : 0);
                }
                if (wasEnabled != shouldEnable)
                    atomic_store_explicit(&requestEpoch, epoch + 1, memory_order_relaxed);
                CFTimeInterval now = CACurrentMediaTime();
                uint64_t source = atomic_load_explicit(&sourceSubmissions, memory_order_relaxed);
                uint64_t real = atomic_load_explicit(&realPresented, memory_order_relaxed);
                uint64_t temporal = atomic_load_explicit(&temporalCalls, memory_order_relaxed);
                uint64_t generated = atomic_load_explicit(&gameMidpoints, memory_order_relaxed);
                uint64_t fixture = atomic_load_explicit(&fixtureMidpoints, memory_order_relaxed);
                uint64_t image = atomic_load_explicit(&imageMidpoints, memory_order_relaxed);
                if (wasEnabled != shouldEnable) {
                    start = now;
                    lastSource = source;
                    lastReal = real;
                    lastTemporal = temporal;
                    elapsed = 0;
                    traceStall = (FXFGTraceStall){0};
                    lastGame = generated; lastFixture = fixture; lastImage = image;
                    recentImage = recentGame = recentFixture = recentSource = recentReal = recentTemporal = 0;
                } else if (now - start >= 1) {
                    elapsed = now - start;
                    recentSource = source - lastSource;
                    recentReal = real - lastReal;
                    // Leave the single export available for the admitted ON interval.
                    if (shouldEnable || !traceOnlyWhileEnabled) {
                        const char *stall = fxfg_trace_stall_step(&traceStall, elapsed, recentSource, recentReal);
                        if (stall) fxfg_trace_dump(stall);
                    }
                    recentTemporal = temporal - lastTemporal;
                    recentImage = image - lastImage;
                    recentGame = generated - lastGame; recentFixture = fixture - lastFixture;
                    lastGame = generated; lastFixture = fixture; lastImage = image;
                    start = now;
                    lastSource = source;
                    lastReal = real;
                    lastTemporal = temporal;
                }

                NSString *state = @"disabled";
                if (want) {
                    if (!supported) state = @"unsupported";
                    else if (!admitted) state = @"waiting_for_target";
                    else if (recentFixture) state = @"controlled_fixture";
                    else if (recentImage) state = @"image_approximation_generation";
                    else if (recentGame) state = @"verified_scene_generation";
                    else if (!recentSource) state = @"waiting_for_present";
                    else if (getenv("PROTON_FX_FXFG_IMAGE")) state = @"image_fallback";
                    else if (!recentTemporal) state = @"missing_temporal_inputs";
                    else state = @"missing_frame_binding";
                }
                NSMutableDictionary *fallbackCounts = [NSMutableDictionary dictionary];
                uint64_t fallbackTotal = 0;
                NSArray<NSString *> *labels = imageFallbackLabels();
                for (unsigned i=0; i<FXFGImageFallbackCount; ++i) {
                    uint64_t count = atomic_load_explicit(&imageFallbacks[i],memory_order_relaxed);
                    fallbackCounts[labels[i]] = @(count); fallbackTotal += count;
                }
                const BOOL presentationFeedback = recentReal > 0 || recentGame + recentFixture + recentImage > 0;
                // Report one coherent snapshot. This never causes a vendor load
                // or treats mere candidate mapping as verified DXMT dispatch.
                uint32_t vendorABI = fxfg_vendor_verified_abi();
                NSDictionary *status = @{
                    @"image_fallback_counts": fallbackCounts,
                    @"image_last_fallback": fallbackTotal ? labels[atomic_load_explicit(&lastImageFallback,memory_order_relaxed)] : @"none",
                    @"schema": @1, @"worker_pid": @(getpid()), @"worker_nonce": workerNonce,
                    @"wmtr_ring_observed": @(atomic_load_explicit(&ringObserved, memory_order_acquire)),
                    @"image_presented_in_interval": @(shouldEnable && wasEnabled && recentImage > 0),
                    @"target_admitted": @(admitted), @"updated_at": @([NSDate date].timeIntervalSince1970),
                    @"compare_mode": @(fxfg_compare_mode()), @"vendor_dispatch_abi": @(vendorABI), @"vendor_dispatch_slots": @(vendorABI == 1 ? fxfg_vendor_verified_slots() : 0u),
                    @"requested": @(want), @"supported": @(supported), @"active": @((BOOL)(shouldEnable && wasEnabled && (recentGame + recentImage) > 0)), @"state": state, @"fx_version": (NSBundle.mainBundle.infoDictionary[@"CFBundleShortVersionString"] ?: @"unknown"),
                    @"wmtr_present_requests_per_second": elapsed > 0 ? @(recentSource / elapsed) : NSNull.null,
                    @"presentation_feedback_available": @(presentationFeedback),
                    @"real_presented_fps": elapsed > 0 && presentationFeedback ? @(recentReal / elapsed) : NSNull.null,
                    @"final_presented_fps": elapsed > 0 && presentationFeedback ? @((recentReal + recentGame + recentFixture + recentImage) / elapsed) : NSNull.null,
                    @"acquired_real_submissions": @(atomic_load_explicit(&adopted, memory_order_relaxed)),
                    @"acquired_real_fallbacks": @(atomic_load_explicit(&declined, memory_order_relaxed)),
                    @"acquired_real_callbacks": @(atomic_load_explicit(&acquiredCallbacks, memory_order_relaxed)),
                    @"acquired_real_positive": @(atomic_load_explicit(&acquiredShown, memory_order_relaxed)),
                    @"stock_real_callbacks": @(atomic_load_explicit(&stockCallbacks, memory_order_relaxed)),
                    @"stock_real_positive": @(atomic_load_explicit(&stockShown, memory_order_relaxed)),
                    @"image_generated_presentations": @(image),
                    @"image_generated_presented_fps": elapsed > 0 ? @(recentImage / elapsed) : NSNull.null,
                    @"generated_presentations": @(generated),
                    @"generated_presented_fps": elapsed > 0 ? @(recentGame / elapsed) : NSNull.null,
                    @"fixture_generated_presentations": @(fixture),
                    @"fixture_generated_presented_fps": elapsed > 0 ? @(recentFixture / elapsed) : NSNull.null,
                    @"temporal_scale_calls_in_sample": @(recentTemporal)
                };
                if (traceEnabled) {
                    NSMutableDictionary *tracedStatus = [status mutableCopy];
                    tracedStatus[@"fixture_trace"] = @{
                        @"control_epoch": @(atomic_load_explicit(&requestEpoch, memory_order_relaxed)),
                        @"offscreen_epoch": @(fxfg_offscreen_epoch()),
                        @"offscreen_mode_enabled": @(atomic_load_explicit(&offscreenMode, memory_order_relaxed)),
                        @"armed_acquires_total": @(atomic_load_explicit(&tracedAcquireCalls, memory_order_relaxed)),
                        @"armed_stock_submissions_total": @(atomic_load_explicit(&tracedStockSubmissions, memory_order_relaxed)),
                        @"armed_stock_callbacks_total": @(atomic_load_explicit(&tracedStockCallbacks, memory_order_relaxed)),
                        @"armed_stock_positive_total": @(atomic_load_explicit(&tracedStockPositive, memory_order_relaxed))
                    };
                    status = tracedStatus;
                }
                // Legacy counters aggregate all host layers. Preserve them for diagnostics,
                // but never expose them as qualified game FPS to a launcher.
                NSMutableDictionary *qualified=[status mutableCopy];
                NSMutableDictionary *aggregate=[NSMutableDictionary dictionary];
                for (NSString *key in @[@"real_presented_fps",@"final_presented_fps",
                        @"image_generated_presented_fps",@"generated_presented_fps",@"fixture_generated_presented_fps"]) {
                    aggregate[key]=status[key] ?: NSNull.null;
                    qualified[key]=NSNull.null;
                }
                qualified[@"host_aggregate_fps"]=aggregate;
                qualified[@"fps_scope"]=@"unbound";
                NSDictionary *sessionReceipts = fxfg_session_drain();
                if (!traceOnlyWhileEnabled && !shouldEnable && [sessionReceipts[@"off_feedback_gap"] boolValue])
                    fxfg_trace_dump("bound_off_feedback_below_floor");
                if (sessionReceipts) qualified[@"wmtr_session_receipts"] = sessionReceipts;
                qualified[@"game_stream_id"]=NSNull.null;
                qualified[@"original_render_fps"]=NSNull.null;
                qualified[@"game_fps_valid"]=@NO;
                status=qualified;
                NSData *json = [NSJSONSerialization dataWithJSONObject:status options:NSJSONWritingSortedKeys error:nil];
                [json writeToFile:statusPath options:NSDataWritingAtomic error:nil];
            }
        });
        dispatch_activate(timer);
    });
}
