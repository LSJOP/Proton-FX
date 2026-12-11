#import "FXFGSessionReceipts.h"
#import <objc/runtime.h>
#include <math.h>
#include <os/lock.h>
#include <stdlib.h>
#include <string.h>

enum { maxReceipts = 2048, maxLayers = 32 };
typedef struct { uint64_t view, hwnd, layer; } Attachment;
typedef struct { FXFGSessionFrame frame; double time; const char *kind; } Receipt;
static Attachment attachments[maxLayers];
static Receipt receipts[maxReceipts];
static uint64_t sequence, nextLayer, loss;
static double openedAt;
static unsigned pending;
static os_unfair_lock lock = OS_UNFAIR_LOCK_INIT;
static const char layerKey, frameKey;

static BOOL active(void) {
    static dispatch_once_t once;
    static BOOL enabled;
    dispatch_once(&once, ^{
        const char *flag = getenv("PROTON_FX_FXFG_BOUND_SESSION");
        enabled = flag && strcmp(flag, "1") == 0;
    });
    return enabled;
}

void fxfg_session_attach(uint64_t hwnd, uint64_t view, CAMetalLayer *layer) {
    if (!active() || !hwnd || hwnd > UINT32_MAX || !view || !layer) return;
    os_unfair_lock_lock(&lock);
    for (unsigned i = 0; i < maxLayers; ++i) if (!attachments[i].view) {
        const uint64_t id = ++nextLayer;
        attachments[i] = (Attachment){view, hwnd, id};
        objc_setAssociatedObject(layer, &layerKey, @(id), OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        objc_setAssociatedObject(layer, &frameKey, @0, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        os_unfair_lock_unlock(&lock);
        return;
    }
    ++loss; // Ambiguous/overflowed attachment state cannot qualify.
    os_unfair_lock_unlock(&lock);
}

void fxfg_session_detach(uint64_t view) {
    if (!active() || !view) return;
    os_unfair_lock_lock(&lock);
    for (unsigned i = 0; i < maxLayers; ++i)
        if (attachments[i].view == view) attachments[i] = (Attachment){0};
    os_unfair_lock_unlock(&lock);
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
        else ++loss;
        break;
    }
    os_unfair_lock_unlock(&lock);
}

NSDictionary *fxfg_session_drain(void) {
    if (!active()) return nil;
    Attachment layerCopy[maxLayers];
    Receipt copy[maxReceipts];
    os_unfair_lock_lock(&lock);
    memcpy(layerCopy, attachments, sizeof layerCopy);
    const unsigned n = pending;
    memcpy(copy, receipts, n * sizeof *copy);
    pending = 0;
    const uint64_t batch = ++sequence, dropped = loss;
    const double closed = CACurrentMediaTime();
    const double opened = openedAt;
    openedAt = closed;
    os_unfair_lock_unlock(&lock);

    NSMutableArray *layers = [NSMutableArray array];
    NSMutableArray *frames = [NSMutableArray arrayWithCapacity:n];
    for (unsigned i = 0; i < maxLayers; ++i) if (layerCopy[i].view)
        [layers addObject:@{@"hwnd": @(layerCopy[i].hwnd), @"layer": @(layerCopy[i].layer)}];
    for (unsigned i = 0; i < n; ++i)
        [frames addObject:@{@"layer": @(copy[i].frame.layer), @"frame": @(copy[i].frame.frame),
                            @"kind": @(copy[i].kind), @"time": @(copy[i].time)}];
    return @{@"scope": @"unqualified_wmtr_receipts", @"sequence": @(batch), @"loss": @(dropped),
             @"opened_at": @(opened), @"closed_at": @(closed), @"layers": layers, @"frames": frames};
}
