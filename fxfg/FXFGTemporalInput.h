#import "FXFGOpticalFlow.h"
#import "FXFGInterpolator.h"

#include <stdint.h>

NS_ASSUME_NONNULL_BEGIN
// Optional input producer; owns no CAMetalLayer and does not commit/submit/present.
// Owner must use tracked, immutable source textures and one ordered GPU queue.
// On command failure or a discontinuity, call reset before the next pair.
API_AVAILABLE(macos(26.0))
@interface FXFGTemporalInput : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (instancetype)initWithEstimator:(nullable FXFGOpticalFlow *)estimator;
// depth is the producer's verified, normalized R32Float depth on the render grid.
// motionAllocation is an owner-assigned unique allocation token (not a frame id).
- (nullable id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)cb
                           previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                              depth:(id<MTLTexture>)depth
                           interval:(const FXFGSceneInterval *)interval
                           evidence:(FXFGInputEvidence)evidence
                   motionAllocation:(uint64_t)motionAllocation
                           decision:(FXFGFrameDecision *)decision;
// Presenter handoff. All arguments refer to one immutable submission interval.
// Stable allocation IDs and producer evidence are assigned by the renderer.
// On FGMetal, pass nil suppliedMotion and the nonzero token for the distinct GPU scratch allocation.
// On supplied routes, the texture is already on the depth grid and the source
// explicitly stamps it, its exact previous color and current-frame semantics.
// The returned texture is private and held until finishProducer on this same
// serial owner. Do not call finish before the presenter (or GPU fallback) has
// released *all* texture use. This object never submits or acquires a drawable.
- (nullable id<MTLTexture>)offerOn:(id<MTLCommandBuffer>)producer
                         previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                            depth:(id<MTLTexture>)depth
                   suppliedMotion:(nullable id<MTLTexture>)suppliedMotion
                         interval:(const FXFGSceneInterval *)interval
                          binding:(FXFGInputBinding)binding
                            route:(FXFGInputRoute)route
                 motionAllocation:(uint64_t)motionAllocation
                         decision:(FXFGFrameDecision *)decision;
- (void)finishProducer:(id<MTLCommandBuffer>)producer rendered:(BOOL)rendered;
// Also call on a skipped offer, producer discontinuity or upstream failure.
// If output is still in flight, the history reset waits for its release.
- (void)reset;
@end
NS_ASSUME_NONNULL_END
