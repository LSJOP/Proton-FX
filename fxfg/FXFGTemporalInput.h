#import "FXFGOpticalFlow.h"
#import "FXFGInterpolator.h"

NS_ASSUME_NONNULL_BEGIN
// Optional input producer; owns no CAMetalLayer and does not commit/submit/present.
// Owner must use tracked, immutable source textures and one ordered GPU queue.
// On command failure or a discontinuity, call reset before the next pair.
API_AVAILABLE(macos(26.0))
@interface FXFGTemporalInput : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (instancetype)initWithEstimator:(FXFGOpticalFlow *)estimator;
// depth is the producer's verified, normalized R32Float depth on the render grid.
// motionAllocation is an owner-assigned unique allocation token (not a frame id).
- (nullable id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)cb
                           previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                              depth:(id<MTLTexture>)depth
                           interval:(const FXFGSceneInterval *)interval
                           evidence:(FXFGInputEvidence)evidence
                   motionAllocation:(uint64_t)motionAllocation
                           decision:(FXFGFrameDecision *)decision;
- (void)reset;
@end
NS_ASSUME_NONNULL_END
