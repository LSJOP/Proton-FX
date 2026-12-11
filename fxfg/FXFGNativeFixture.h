#import "FXFGOffscreen.h"

NS_ASSUME_NONNULL_BEGIN
// Synthetic scene only, invoked exclusively by an explicit offline fixture boot.
@interface FXFGNativeFixture : NSObject
- (nullable instancetype)initWithColor:(id<MTLTexture>)color;
- (nullable FXFGOffscreenScene *)encodeOn:(id<MTLCommandBuffer>)buffer
                                   color:(id<MTLTexture>)color
                                    pair:(FXFGOffscreenColors)pair
                                    rate:(unsigned)rate
                            realTargetAt:(CFTimeInterval *)realTarget;
- (CFTimeInterval)timingAdvance;
- (void)observeRealPresentedAt:(CFTimeInterval)presented requestedAt:(CFTimeInterval)requested;
@end
NS_ASSUME_NONNULL_END
