#import "FXFGAppleMotion.h"
#include "FXFGInputContract.h"

NS_ASSUME_NONNULL_BEGIN

// An asynchronously produced field. Retain the result, not just its Metal
// view, through every consumer GPU command. Stamps refer to exact color
// allocations/serials, not merely to a pair of textures of matching sizes.
API_AVAILABLE(macos(26.0))
@interface FXFGVTField : NSObject
- (instancetype)init NS_UNAVAILABLE;
@property(nonatomic, readonly) id<MTLTexture> grid;
@property(nonatomic, readonly) FXFGTextureStamp previousColor;
@property(nonatomic, readonly) FXFGTextureStamp currentColor;
@property(nonatomic, readonly) double deadline;
@end

typedef void (^FXFGVTReady)(FXFGVTField * _Nullable field) API_AVAILABLE(macos(26.0));

// Bounded single-flight bridge. Call from the ordered color producer owner;
// it never commits the producer or waits. It is deliberately not wired into
// the WMTR presenter: the caller must secure an exact real depth/projection
// pack and defend the display deadline before accepting the derived field.
API_AVAILABLE(macos(26.0))
@interface FXFGVTBridge : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (nullable instancetype)initWithQueue:(id<MTLCommandQueue>)queue
                          lumaPipeline:(id<MTLComputePipelineState>)luma
                             colorSize:(MTLSize)color
                   calibratedGridSize:(MTLSize)expected;
// First-use setup only, before the first real offer. Discards the result.
- (void)primeOnQueue:(id<MTLCommandQueue>)queue scratch:(id<MTLTexture>)scratch
          preparation:(dispatch_group_t)preparation;
- (BOOL)encodeOnProducer:(id<MTLCommandBuffer>)producer
                previous:(id<MTLTexture>)previous current:(id<MTLTexture>)current
           previousStamp:(FXFGTextureStamp)previousStamp
            currentStamp:(FXFGTextureStamp)currentStamp
                deadline:(double)deadline completion:(FXFGVTReady)completion;
@end
NS_ASSUME_NONNULL_END
