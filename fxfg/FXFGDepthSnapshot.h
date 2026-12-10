#import <Metal/Metal.h>
#include "FXFGFrameGate.h"

NS_ASSUME_NONNULL_BEGIN
typedef struct {
    FXFGTextureStamp renderDepth, currentColor;
    uint64_t storePass, projectionPass;
    bool singleSampleStored, verifiedProjection;
} FXFGDepthSnapshotEvidence;

// Copy only the depth aspect of a verified stored attachment using the
// producer's ordered GPU command buffer. The caller supplies a distinct,
// pool-owned R32Float destination and must retain it through consumption.
// No depth normalization, fake fallback texture or camera inference.
BOOL fxfg_encode_depth_snapshot(id<MTLCommandBuffer> cb, id<MTLComputePipelineState> pipeline,
    id<MTLTexture> depth, id<MTLTexture> destination, FXFGDepthSnapshotEvidence evidence);
NS_ASSUME_NONNULL_END
