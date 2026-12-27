#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

void fxfg_control_start(void);
void fxfg_control_ring_ready(void);
unsigned fxfg_compare_mode(void);
void fxfg_observe_temporal_scale(void);
void fxfg_observe_acquire_call(void);
void fxfg_observe_present(id<CAMetalDrawable> drawable, BOOL acquired, id<MTLCommandBuffer> buffer);

BOOL fxfg_try_acquired_present(id<MTLCommandBuffer> buffer, id<CAMetalDrawable> drawable,
                               CFTimeInterval duration, BOOL timed);

BOOL fxfg_experiment_requested(void);
BOOL fxfg_offscreen_requested(void);

uint64_t fxfg_offscreen_epoch(void);
uint64_t fxfg_offscreen_layer_epoch(CAMetalLayer *layer);
void fxfg_offscreen_record_request(uint64_t epoch);
void fxfg_offscreen_record_feedback(uint64_t epoch, BOOL midpoint, BOOL fixture, CFTimeInterval time);

// Image fallbacks remain separate from verified scene provenance.
typedef enum {
    FXFGImageMotionBusy, FXFGImageMotionTimeout, FXFGImageSceneCut,
    FXFGImageSourceFailed, FXFGImageEncodeFailed, FXFGImagePresentFailed,
    FXFGImageDeadlineMissed, FXFGImageUnsupported, FXFGImageFallbackCount
} FXFGImageFallback;
void fxfg_image_record_fallback(FXFGImageFallback reason);
