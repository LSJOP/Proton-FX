#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>
#include "FXFGInputContract.h"

NS_ASSUME_NONNULL_BEGIN
// A WMTR-only target handle. It must never enter a vendor drawable operation
// other than the texture getter.
id _Nullable fxfg_offscreen_acquire(CAMetalLayer *layer, BOOL *handled);
BOOL fxfg_offscreen_submit(id target, id<MTLCommandBuffer> buffer, double duration);

typedef struct {
    FXFGTextureStamp previousColor, currentColor;
} FXFGOffscreenColors;

// Scene producers bind to these actual slots, never to a guessed Present ID.
// Borrowed stamps expire with the exact target loan.
BOOL fxfg_offscreen_colors(id target, FXFGOffscreenColors *colors);

// Trusted host-only integration point. Textures and resource owners must be
// immutable through the consuming GPU completion. Evidence is not obtained
// here; unverified WMTR calls still use fxfg_offscreen_submit.
@interface FXFGOffscreenScene : NSObject
@property(nonatomic, strong) id<MTLTexture> depth;
@property(nonatomic, strong, nullable) id<MTLTexture> motion;
@property(nonatomic, strong, nullable) id<MTLLibrary> estimatorLibrary;
@property(nonatomic, strong, nullable) id resourceLifetime;
@property(nonatomic) FXFGSceneInterval interval;
@property(nonatomic) FXFGInputBinding binding;
@property(nonatomic) FXFGInputRoute route;
@property(nonatomic) BOOL fixture; // receipt label only; never proves game inputs
@end
BOOL fxfg_offscreen_submit_scene(id target, id<MTLCommandBuffer> buffer, double duration,
                                 FXFGOffscreenScene * _Nullable scene);
NS_ASSUME_NONNULL_END
