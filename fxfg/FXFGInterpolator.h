#import <Metal/Metal.h>
#import <simd/simd.h>
#include "FXFGFrameGate.h"

NS_ASSUME_NONNULL_BEGIN

typedef struct {
    float nearPlane, farPlane, verticalFOV, aspectRatio;
    simd_float2 jitter, motionVectorScale;
    BOOL reversedDepth;
} FXFGCamera;

// All inputs must describe the same real-frame interval. The caller owns synchronization,
// and keeps previousColor immutable until the submitted command buffer completes.
API_AVAILABLE(macos(26.0))
@interface FXFGInterpolator : NSObject

- (instancetype)init NS_UNAVAILABLE;
- (nullable instancetype)initWithColor:(id<MTLTexture>)color
                                depth:(id<MTLTexture>)depth
                               motion:(id<MTLTexture>)motion;

// Call on one encoding thread with one queue. Consume the returned private output before
// reusing it on that queue. A reset encode seeds history and returns nil by design.
- (nullable id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)commandBuffer
                     previousColor:(id<MTLTexture>)previousColor
                      currentColor:(id<MTLTexture>)currentColor
                             depth:(id<MTLTexture>)depth
                            motion:(id<MTLTexture>)motion
                            camera:(FXFGCamera)camera
                         deltaTime:(float)deltaTime
                      resetHistory:(BOOL)resetHistory;


// An opt-in producer must submit actual texture stamps and an ordered presentation
// clock. A nil return always leaves the caller on ordinary presentation.
- (nullable id<MTLTexture>)encodeBoundOn:(id<MTLCommandBuffer>)commandBuffer
                         previousColor:(id<MTLTexture>)previousColor
                          currentColor:(id<MTLTexture>)currentColor
                                 depth:(id<MTLTexture>)depth
                                motion:(id<MTLTexture>)motion
                              interval:(const FXFGSceneInterval *)interval
                              decision:(FXFGFrameDecision *)decision;
- (void)invalidateBoundHistory;

@end

NS_ASSUME_NONNULL_END
