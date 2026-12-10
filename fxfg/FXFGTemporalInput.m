#import "FXFGTemporalInput.h"

@implementation FXFGTemporalInput {
    FXFGOpticalFlow *_estimator;
    FXFGInterpolator *_interpolator;
    MTLPixelFormat _format;
    NSUInteger _width, _height, _depthWidth, _depthHeight;
}
- (instancetype)initWithEstimator:(FXFGOpticalFlow *)estimator {
    if ((self = [super init])) _estimator = estimator;
    return self;
}
- (void)reset { [_interpolator invalidateBoundHistory]; }
- (id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)cb
                  previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                     depth:(id<MTLTexture>)depth
                  interval:(const FXFGSceneInterval *)source
                  evidence:(FXFGInputEvidence)evidence
          motionAllocation:(uint64_t)motionAllocation
                  decision:(FXFGFrameDecision *)decision {
    *decision = (FXFGFrameDecision){.disposition = FXFGStockMissingProvenance};
    FXFGSceneInterval interval;
    if (!source || previous.width != source->previousColor.width ||
        previous.height != source->previousColor.height ||
        current.width != source->currentColor.width || current.height != source->currentColor.height ||
        depth.width != source->depth.width || depth.height != source->depth.height) {
        [self reset];
        return nil;
    }
    FXFGTextureStamp outputStamp = source->depth;
    outputStamp.allocation = motionAllocation;
    if (!fxfg_input_interval(source, outputStamp, evidence, &interval)) {
        [self reset];
        return nil;
    }
    id<MTLTexture> motion = [_estimator encodeMotionOn:cb previous:previous current:current
                                                   depth:depth viewport:evidence.viewport];
    if (!motion || motion.width != outputStamp.width || motion.height != outputStamp.height) {
        [self reset];
        return nil;
    }
    if (!_interpolator || _format != current.pixelFormat || _width != current.width ||
        _height != current.height || _depthWidth != depth.width || _depthHeight != depth.height) {
        _interpolator = [[FXFGInterpolator alloc] initWithColor:current depth:depth motion:motion];
        _format = current.pixelFormat; _width = current.width; _height = current.height;
        _depthWidth = depth.width; _depthHeight = depth.height;
    }
    if (!_interpolator) return nil;
    return [_interpolator encodeBoundOn:cb previousColor:previous currentColor:current depth:depth
                                  motion:motion interval:&interval decision:decision];
}
@end
