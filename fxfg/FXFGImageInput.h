#import "FXFGOffscreen.h"

#import "FXFGVTBridge.h"
#import "FXFGInterpolator.h"
NS_ASSUME_NONNULL_BEGIN
BOOL fxfg_image_extent_supported(NSUInteger width, NSUInteger height);
// Approximate image-only inputs. Never passes the scene-input provenance gate.
API_AVAILABLE(macos(26.0))
@interface FXFGImageInput : NSObject
- (nullable instancetype)initWithQueue:(id<MTLCommandQueue>)queue color:(id<MTLTexture>)color;
// Offscreen setup publishes the owner only once this group has drained.
- (nullable instancetype)initWithQueue:(id<MTLCommandQueue>)queue color:(id<MTLTexture>)color
                           preparation:(nullable dispatch_group_t)preparation;
- (BOOL)encodeOn:(id<MTLCommandBuffer>)producer previous:(id<MTLTexture>)previous
        current:(id<MTLTexture>)current pair:(FXFGOffscreenColors)pair deadline:(double)deadline
     authorized:(BOOL (^)(void))authorized
     completion:(void (^)(id<MTLCommandBuffer>, id<MTLTexture> _Nullable))completion;
@end
NS_ASSUME_NONNULL_END
