#import "FXFGVTBridge.h"
#include "FXFGVTGrid.h"
NS_ASSUME_NONNULL_BEGIN

// Reproject a validated provider's coarse backwards pixel field onto the
// actual stored normalized-depth grid. The caller supplies the calibrated
// layout, same-frame depth stamp and private output. Never an image-capture
// path, and no CPU vector or pixel inspection in the bridge.
BOOL fxfg_encode_registered_vt(id<MTLCommandBuffer> command,
    id<MTLComputePipelineState> pipeline, FXFGVTField *field,
    FXFGVTGridCalibration calibration, FXFGColorViewport viewport,
    FXFGTextureStamp depthStamp, id<MTLTexture> realDepth, id<MTLTexture> output)
    API_AVAILABLE(macos(26.0));
NS_ASSUME_NONNULL_END
