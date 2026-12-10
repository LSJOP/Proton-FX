#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

// A WMTR-only target handle. It must never enter a vendor drawable operation
// other than the texture getter.
id fxfg_offscreen_acquire(CAMetalLayer *layer, BOOL *handled);
BOOL fxfg_offscreen_submit(id target, id<MTLCommandBuffer> buffer, double duration);
