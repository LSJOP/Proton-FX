#import "FXFGSessionReceipts.h"
#import "FXFGLayerGate.h"
#import "FXFGDevLayerTag.h"
#import <AppKit/AppKit.h>
#import <objc/runtime.h>
#include <math.h>
#include <os/lock.h>
#include <stdlib.h>
#include <string.h>

enum { maxReceipts = 2048, maxLayers = 32 };
typedef struct {
    uint64_t view, hwnd, layer;
    double observedAt, drawableWidth, drawableHeight;
    BOOL visible, foreground, tagged;
    uint8_t devTag[FXFG_DEV_TAG_BYTES];
} Attachment;
typedef struct { FXFGSessionFrame frame; double time; const char *kind; } Receipt;
static Attachment attachments[maxLayers];
static __weak NSView *nativeViews[maxLayers];
static __weak CAMetalLayer *nativeLayers[maxLayers];
static BOOL visibilityPending;
static Receipt receipts[maxReceipts];
static uint64_t sequence, nextLayer, loss;
static FXFGLayerGate gate;
static double openedAt;
static unsigned pending;
static os_unfair_lock lock = OS_UNFAIR_LOCK_INIT;
static const char layerKey, frameKey;
static uint8_t devTagKey[FXFG_DEV_TAG_BYTES];
static BOOL devTagsEnabled, sessionMode;
static FXFGOffProof off;
static FXFGDevLayerTags devTags;

static BOOL active(void) {
    static dispatch_once_t once;
    static BOOL enabled;
    dispatch_once(&once, ^{
        const char *flag = getenv("PROTON_FX_FXFG_BOUND_SESSION");
        enabled = flag && strcmp(flag, "1") == 0;
        const char *key = getenv("PROTON_FX_FXFG_SESSION_KEY");
        sessionMode = key != NULL;
        if (enabled) devTagsEnabled = fxfg_dev_layer_key(
            sessionMode ? key : getenv("PROTON_FX_FXFG_DEV_LAYER_KEY"), devTagKey);
    });
    return enabled;
}

void fxfg_session_attach(uint64_t hwnd, uint64_t view, CAMetalLayer *layer, NSView *nativeView) {
    if (!active() || !hwnd || hwnd > UINT32_MAX || !view || !layer) return;
    os_unfair_lock_lock(&lock);
    fxfg_layer_gate_revoke(&gate, sequence); // any new attachment breaks unique ownership
    for (unsigned i = 0; i < maxLayers; ++i) if (!attachments[i].view) {
        const uint64_t id = ++nextLayer;
        attachments[i] = (Attachment){.view=view, .hwnd=hwnd, .layer=id};
        if (devTagsEnabled)
            attachments[i].tagged = fxfg_dev_layer_tag(&devTags, devTagKey, hwnd, view,
                                                       (uint64_t)(uintptr_t)layer,
                                                       attachments[i].devTag);
        nativeViews[i] = nativeView;
        nativeLayers[i] = nativeView ? layer : nil;
        objc_setAssociatedObject(layer, &layerKey, @(id), OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        objc_setAssociatedObject(layer, &frameKey, @0, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        os_unfair_lock_unlock(&lock);
        return;
    }
    if (devTagsEnabled) devTags.invalid = true;
    ++loss; // Ambiguous/overflowed attachment state cannot qualify.
    os_unfair_lock_unlock(&lock);
}

void fxfg_session_detach(uint64_t view) {
    if (!active() || !view) return;
    os_unfair_lock_lock(&lock);
    for (unsigned i = 0; i < maxLayers; ++i)
        if (attachments[i].view == view) {
            fxfg_layer_gate_revoke(&gate, sequence);
            attachments[i] = (Attachment){0};
            nativeViews[i] = nil;
            nativeLayers[i] = nil;
        }
    os_unfair_lock_unlock(&lock);
}

// Must hold lock. Do not infer ownership from a topmost/visible match:
// every tracked attachment counts against uniqueness, including hidden ones.
static BOOL uniqueLive(uint64_t candidate, double now) {
    if (!candidate) return NO;
    Attachment found = {0};
    for (unsigned i = 0; i < maxLayers; ++i) if (attachments[i].view) {
        if (found.layer || attachments[i].layer != candidate) return NO;
        found = attachments[i];
    }
    if (sessionMode && (!found.tagged || devTags.invalid ||
                        found.drawableWidth != 1920 || found.drawableHeight != 1080)) return NO;
    return fxfg_layer_gate_live(candidate, found.layer, found.visible, found.foreground,
                                found.observedAt, now);
}

BOOL fxfg_session_admit(uint64_t layer, uint64_t receiptSequence) {
    if (!active()) return NO;
    os_unfair_lock_lock(&lock);
    BOOL accepted = !sessionMode && !loss && fxfg_layer_gate_admit(&gate, layer, receiptSequence, sequence,
                                                  uniqueLive(layer, CACurrentMediaTime()));
    os_unfair_lock_unlock(&lock);
    return accepted;
}

BOOL fxfg_session_admit_tagged(uint64_t layer, uint64_t proof, NSString *tag) {
    uint8_t bytes[FXFG_DEV_TAG_BYTES];
    if (!active() || !sessionMode || ![tag isKindOfClass:NSString.class] ||
        tag.length != FXFG_DEV_TAG_HEX || !fxfg_dev_layer_key(tag.UTF8String, bytes)) return NO;
    os_unfair_lock_lock(&lock);
    BOOL accepted = NO;
    const double now = CACurrentMediaTime();
    if (!gate.layer && !loss && proof > 1 && proof > gate.lastSequence &&
        proof <= sequence && sequence - proof <= 4 && uniqueLive(layer, now)) {
        for (unsigned i = 0; i < maxLayers; ++i) {
            if (attachments[i].layer != layer || memcmp(attachments[i].devTag, bytes, sizeof bytes)) continue;
            if (off.layer != layer) off = (FXFGOffProof){.layer = layer};
            if (proof <= off.proof) break;
            off.proof = proof;
            if (off.since && off.last - off.since >= 10 && now - off.last <= .75)
                accepted = fxfg_layer_gate_admit(&gate, layer, proof, sequence, true);
            break;
        }
    }
    os_unfair_lock_unlock(&lock);
    return accepted;
}

BOOL fxfg_session_admitted(void) {
    if (!active()) return NO;
    os_unfair_lock_lock(&lock);
    BOOL admitted = fxfg_layer_gate_keep(&gate, !loss && uniqueLive(gate.layer, CACurrentMediaTime()), sequence);
    os_unfair_lock_unlock(&lock);
    return admitted;
}

uint64_t fxfg_session_admission_sequence(CAMetalLayer *layer) {
    if (!layer || !active()) return 0;
    os_unfair_lock_lock(&lock);
    uint64_t id = [objc_getAssociatedObject(layer, &layerKey) unsignedLongLongValue];
    BOOL allowed = fxfg_layer_gate_keep(&gate, !loss && uniqueLive(gate.layer, CACurrentMediaTime()), sequence)
                   && id == gate.layer;
    uint64_t admission = allowed ? gate.lastSequence : 0;
    os_unfair_lock_unlock(&lock);
    return admission;
}

BOOL fxfg_session_fail_admission(uint64_t expected) {
    if (!active()) return NO;
    os_unfair_lock_lock(&lock);
    const BOOL revoked = fxfg_layer_gate_fail(&gate, expected, sequence);
    os_unfair_lock_unlock(&lock);
    return revoked;
}

BOOL fxfg_session_authorized(CAMetalLayer *layer) {
    return fxfg_session_admission_sequence(layer) != 0;
}

FXFGSessionFrame fxfg_session_frame(CAMetalLayer *layer) {
    if (!active() || !layer) return (FXFGSessionFrame){0};
    os_unfair_lock_lock(&lock);
    FXFGSessionFrame frame = {0};
    uint64_t id = [objc_getAssociatedObject(layer, &layerKey) unsignedLongLongValue];
    for (unsigned i = 0; id && i < maxLayers; ++i) if (attachments[i].layer == id) {
        frame = (FXFGSessionFrame){id, [objc_getAssociatedObject(layer, &frameKey) unsignedLongLongValue] + 1};
        objc_setAssociatedObject(layer, &frameKey, @(frame.frame), OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        break;
    }
    os_unfair_lock_unlock(&lock);
    return frame;
}

void fxfg_session_receipt(FXFGSessionFrame frame, const char *kind, double time) {
    if (!frame.layer || !frame.frame || !isfinite(time) || time <= 0) return;
    os_unfair_lock_lock(&lock);
    for (unsigned i = 0; i < maxLayers; ++i) if (attachments[i].layer == frame.layer) {
        if (pending < maxReceipts) receipts[pending++] = (Receipt){frame, time, kind};
        else { ++loss; fxfg_layer_gate_revoke(&gate, sequence); }
        break;
    }
    os_unfair_lock_unlock(&lock);
}

// Coalesce with the existing status timer. Never block a rendering thread
// on AppKit or hold the receipt lock while inspecting an NSWindow.
static void requestVisibility(void) {
    os_unfair_lock_lock(&lock);
    const BOOL pending = visibilityPending;
    visibilityPending = YES;
    os_unfair_lock_unlock(&lock);
    if (pending) return;
    dispatch_async(dispatch_get_main_queue(), ^{
        for (unsigned i = 0; i < maxLayers; ++i) {
            os_unfair_lock_lock(&lock);
            const uint64_t id = attachments[i].layer;
            NSView *view = nativeViews[i];
            CAMetalLayer *layer = nativeLayers[i];
            os_unfair_lock_unlock(&lock);
            if (!id || !view || !layer) continue;
            NSWindow *window = view.window;
            CALayer *viewLayer = view.layer;
            const BOOL attachedToView = viewLayer && (layer == viewLayer || layer.superlayer == viewLayer);
            const BOOL visible = attachedToView && window.isVisible && !window.isMiniaturized
                && (window.occlusionState & NSWindowOcclusionStateVisible)
                && !view.isHiddenOrHasHiddenAncestor && !layer.isHidden && !CGRectIsEmpty(layer.bounds);
            const BOOL foreground = visible && NSApp.isActive && window.isKeyWindow;
            const double at = CACurrentMediaTime();
            const CGSize drawable = layer.drawableSize;
            os_unfair_lock_lock(&lock);
            if (attachments[i].layer == id) {
                attachments[i].observedAt = at;
                attachments[i].visible = visible;
                attachments[i].foreground = foreground;
                attachments[i].drawableWidth = isfinite(drawable.width) ? drawable.width : 0;
                attachments[i].drawableHeight = isfinite(drawable.height) ? drawable.height : 0;
                if (!visible || !foreground) fxfg_layer_gate_revoke(&gate, sequence);
            }
            os_unfair_lock_unlock(&lock);
        }
        os_unfair_lock_lock(&lock);
        visibilityPending = NO;
        os_unfair_lock_unlock(&lock);
    });
}

NSDictionary *fxfg_session_drain(void) {
    if (!active()) return nil;
    requestVisibility();
    Attachment layerCopy[maxLayers];
    Receipt copy[maxReceipts];
    os_unfair_lock_lock(&lock);
    memcpy(layerCopy, attachments, sizeof layerCopy);
    const unsigned n = pending;
    memcpy(copy, receipts, n * sizeof *copy);
    pending = 0;
    const uint64_t batch = ++sequence, dropped = loss;
    const BOOL devTagValid = devTagsEnabled && !devTags.invalid && !dropped;
    const double closed = CACurrentMediaTime();
    const double opened = openedAt;
    BOOL feedbackGap = NO;
    if (sessionMode && off.layer) {
        BOOL valid = !gate.layer && !dropped && batch - off.proof <= 5 &&
                     off.proof > gate.lastSequence && uniqueLive(off.layer, closed);
        unsigned rendered = 0, shown = 0;
        for (unsigned i = 0; valid && i < n; ++i) {
            const Receipt r = copy[i];
            if (r.frame.layer != off.layer || closed - r.time > 2 || r.time > closed) valid = NO;
            else if (!strcmp(r.kind, "render")) {
                if (r.frame.frame > off.render) { off.render = r.frame.frame; ++rendered; }
            } else if (!strcmp(r.kind, "real")) {
                if (r.frame.frame > off.real) { off.real = r.frame.frame; ++shown; }
            } else valid = NO;
        }
        feedbackGap = fxfg_off_feedback_gap(&off, opened, closed, rendered, shown, valid);
        fxfg_off_sample(&off, opened, closed, rendered, shown, valid);
    }
    openedAt = closed;
    os_unfair_lock_unlock(&lock);

    NSMutableArray *layers = [NSMutableArray array];
    NSMutableArray *frames = [NSMutableArray arrayWithCapacity:n];
    for (unsigned i = 0; i < maxLayers; ++i) if (layerCopy[i].view) {
        NSDictionary *row = @{@"hwnd": @(layerCopy[i].hwnd), @"layer": @(layerCopy[i].layer),
                              @"observed_at": @(layerCopy[i].observedAt),
                              @"visible": @(layerCopy[i].visible),
                              @"foreground": @(layerCopy[i].foreground)};
        if (devTagValid && layerCopy[i].tagged) {
            char hex[FXFG_DEV_TAG_HEX + 1];
            const char *digits = "0123456789abcdef";
            for (unsigned j = 0; j < FXFG_DEV_TAG_BYTES; ++j) {
                hex[2*j] = digits[layerCopy[i].devTag[j] >> 4];
                hex[2*j+1] = digits[layerCopy[i].devTag[j] & 15];
            }
            hex[FXFG_DEV_TAG_HEX] = '\0';
            NSMutableDictionary *tagged = [row mutableCopy];
            tagged[sessionMode ? @"session_attach_tag" : @"dev_attach_tag"] = @(hex);
            tagged[sessionMode ? @"drawable_width" : @"dev_drawable_width"] = @(layerCopy[i].drawableWidth);
            tagged[sessionMode ? @"drawable_height" : @"dev_drawable_height"] = @(layerCopy[i].drawableHeight);
            row = tagged;
        }
        [layers addObject:row];
    }
    for (unsigned i = 0; i < n; ++i)
        [frames addObject:@{@"layer": @(copy[i].frame.layer), @"frame": @(copy[i].frame.frame),
                            @"kind": @(copy[i].kind), @"time": @(copy[i].time)}];
    NSDictionary *status = @{@"scope": @"unqualified_wmtr_receipts", @"sequence": @(batch),
                            @"loss": @(dropped), @"opened_at": @(opened),
                            @"closed_at": @(closed), @"layers": layers, @"frames": frames};
    if (feedbackGap && getenv("PROTON_FX_FXFG_TRACE")) {
        NSMutableDictionary *diagnostic = [status mutableCopy];
        diagnostic[@"off_feedback_gap"] = @YES;
        return diagnostic;
    }
    if (!devTagsEnabled || sessionMode) return status;
    NSMutableDictionary *devStatus = [status mutableCopy];
    devStatus[@"dev_attach_tags_valid"] = @(devTagValid);
    return devStatus;
}
