#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

void fxfg_control_start(void);
void fxfg_observe_temporal_scale(void);
void fxfg_observe_present(id<CAMetalDrawable> drawable, BOOL acquired);

BOOL fxfg_try_acquired_present(id<MTLCommandBuffer> buffer, id<CAMetalDrawable> drawable,
                               CFTimeInterval duration, BOOL timed);

BOOL fxfg_offscreen_requested(void);
