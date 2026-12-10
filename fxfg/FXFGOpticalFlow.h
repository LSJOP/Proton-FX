#import <Metal/Metal.h>
#include "FXFGInputContract.h"

NS_ASSUME_NONNULL_BEGIN
// ARC. One instance per ordered queue. Use each returned private texture before
// the next invocation on that queue. No commit, wait, readback or presentation.
@interface FXFGOpticalFlow : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (nullable instancetype)initWithLibrary:(id<MTLLibrary>)library
                                    queue:(id<MTLCommandQueue>)queue
                                 colorSize:(MTLSize)colorSize
                                 depthSize:(MTLSize)depthSize
                                    error:(NSError **)error;
- (nullable id<MTLTexture>)encodeMotionOn:(id<MTLCommandBuffer>)cb
                                 previous:(id<MTLTexture>)previous
                                  current:(id<MTLTexture>)current
                                    depth:(id<MTLTexture>)depth
                                 viewport:(FXFGColorViewport)viewport;
@end
NS_ASSUME_NONNULL_END
