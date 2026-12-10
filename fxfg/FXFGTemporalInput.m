#import "FXFGTemporalInput.h"

static BOOL matches(id<MTLTexture> texture, FXFGTextureStamp stamp,
                    id<MTLCommandBuffer> cb) {
    return texture && texture.device == cb.device &&
        texture.width == stamp.width && texture.height == stamp.height &&
        texture.textureType == MTLTextureType2D && texture.sampleCount == 1 &&
        texture.hazardTrackingMode != MTLHazardTrackingModeUntracked &&
        texture.storageMode != MTLStorageModeMemoryless;
}

@implementation FXFGTemporalInput {
    FXFGOpticalFlow *_estimator;
    FXFGInterpolator *_interpolator;
    id<MTLDevice> _device;
    id<MTLCommandBuffer> _leasedProducer;
    MTLPixelFormat _format, _depthFormat, _motionFormat;
    NSUInteger _width, _height, _depthWidth, _depthHeight;
    uint64_t _configuration;
    FXFGInputRoute _route;
    BOOL _resetAfterLease;
}

- (instancetype)initWithEstimator:(FXFGOpticalFlow *)estimator {
    if ((self = [super init])) _estimator = estimator;
    return self;
}

- (void)reset {
    if (_leasedProducer) { _resetAfterLease = YES; return; }
    [_interpolator invalidateBoundHistory];
}

- (void)finishProducer:(id<MTLCommandBuffer>)producer rendered:(BOOL)rendered {
    if (!_leasedProducer || _leasedProducer != producer) return;
    _leasedProducer = nil;
    const BOOL needsReset = _resetAfterLease || !rendered ||
        producer.status != MTLCommandBufferStatusCompleted;
    _resetAfterLease = NO;
    if (needsReset) [self reset];
}

- (id<MTLTexture>)encodePreparedOn:(id<MTLCommandBuffer>)cb
                         previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                            depth:(id<MTLTexture>)depth motion:(id<MTLTexture>)motion
                         interval:(const FXFGSceneInterval *)interval
                         decision:(FXFGFrameDecision *)decision {
    if (!matches(motion, interval->motion, cb) ||
        (motion.pixelFormat != MTLPixelFormatRG16Float && motion.pixelFormat != MTLPixelFormatRG32Float)) {
        *decision = (FXFGFrameDecision){.disposition = FXFGStockInvalidMetadata};
        [self reset];
        return nil;
    }
    if (!_interpolator || _device != current.device || _format != current.pixelFormat ||
        _depthFormat != depth.pixelFormat || _motionFormat != motion.pixelFormat ||
        _width != current.width || _height != current.height ||
        _depthWidth != depth.width || _depthHeight != depth.height) {
        _interpolator = [[FXFGInterpolator alloc] initWithColor:current depth:depth motion:motion];
        _device = current.device;
        _format = current.pixelFormat; _depthFormat = depth.pixelFormat; _motionFormat = motion.pixelFormat;
        _width = current.width; _height = current.height;
        _depthWidth = depth.width; _depthHeight = depth.height;
    }
    if (!_interpolator) {
        *decision = (FXFGFrameDecision){.disposition = FXFGStockInvalidMetadata};
        return nil;
    }
    return [_interpolator encodeBoundOn:cb previousColor:previous currentColor:current depth:depth
                                  motion:motion interval:interval decision:decision];
}

- (id<MTLTexture>)offerOn:(id<MTLCommandBuffer>)producer
                 previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                    depth:(id<MTLTexture>)depth suppliedMotion:(id<MTLTexture>)suppliedMotion
                 interval:(const FXFGSceneInterval *)source binding:(FXFGInputBinding)binding
                    route:(FXFGInputRoute)route motionAllocation:(uint64_t)motionAllocation
                 decision:(FXFGFrameDecision *)decision {
    if (_leasedProducer) {
        *decision = (FXFGFrameDecision){.disposition = FXFGStockInputBusy};
        _resetAfterLease = YES;
        return nil;
    }
    *decision = (FXFGFrameDecision){.disposition = FXFGStockMissingProvenance};
    if (!producer || producer.status >= MTLCommandBufferStatusCommitted || !producer.commandQueue ||
        !source || !matches(previous, source->previousColor, producer) ||
        !matches(current, source->currentColor, producer) || !matches(depth, source->depth, producer) ||
        depth.pixelFormat != MTLPixelFormatR32Float || previous == current ||
        previous.pixelFormat != current.pixelFormat || depth == previous || depth == current ||
        suppliedMotion == previous || suppliedMotion == current || suppliedMotion == depth ||
        ((route == FXFGInputFGMetal) != (suppliedMotion == nil))) {
        [self reset];
        return nil;
    }
    FXFGTextureStamp stamp = source->motion;
    if (route == FXFGInputFGMetal) {
        stamp = source->depth;
        stamp.allocation = motionAllocation;
    }
    FXFGSceneInterval interval;
    *decision = fxfg_input_prepare(source, stamp, binding, route, &interval);
    if (decision->disposition != FXFGSeedHistory) { [self reset]; return nil; }
    if (_route != route || _configuration != binding.configuration) [self reset];
    _route = route;
    _configuration = binding.configuration;
    id<MTLTexture> motion = suppliedMotion;
    if (route == FXFGInputFGMetal) {
        motion = [_estimator encodeMotionOn:producer previous:previous current:current
                                      depth:depth viewport:binding.images.viewport];
    }
    id<MTLTexture> output = [self encodePreparedOn:producer previous:previous current:current depth:depth
                                           motion:motion interval:&interval decision:decision];
    if (output) _leasedProducer = producer;
    return output;
}

- (id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)cb
                  previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
                     depth:(id<MTLTexture>)depth
                  interval:(const FXFGSceneInterval *)source
                  evidence:(FXFGInputEvidence)evidence
          motionAllocation:(uint64_t)motionAllocation
                  decision:(FXFGFrameDecision *)decision {
    if (_leasedProducer) {
        *decision = (FXFGFrameDecision){.disposition = FXFGStockInputBusy};
        _resetAfterLease = YES;
        return nil;
    }
    if (_route || _configuration) [self reset];
    _route = 0; _configuration = 0;
    *decision = (FXFGFrameDecision){.disposition = FXFGStockMissingProvenance};
    if (!source || !matches(previous, source->previousColor, cb) ||
        !matches(current, source->currentColor, cb) || !matches(depth, source->depth, cb)) {
        [self reset];
        return nil;
    }
    FXFGTextureStamp stamp = source->depth;
    stamp.allocation = motionAllocation;
    FXFGSceneInterval interval;
    if (!fxfg_input_interval(source, stamp, evidence, &interval)) { [self reset]; return nil; }
    id<MTLTexture> motion = [_estimator encodeMotionOn:cb previous:previous current:current
                                                 depth:depth viewport:evidence.viewport];
    return [self encodePreparedOn:cb previous:previous current:current depth:depth motion:motion
                         interval:&interval decision:decision];
}
@end
