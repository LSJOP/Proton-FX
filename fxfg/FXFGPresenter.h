#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

NS_ASSUME_NONNULL_BEGIN

// One owner per layer. Before handing back to stock, stop offers and wait for the
// completion of the accepted offer. The owner configures three drawables and timeout.
@interface FXFGPresenter : NSObject
- (nullable instancetype)initWithLayer:(CAMetalLayer *)layer;
// Source textures stay immutable until completion. A nil generated texture submits
// only the real frame. A rejected offer leaves both textures with the producer.
- (BOOL)offerReal:(id<MTLTexture>)real
        generated:(nullable id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer
    frameInterval:(CFTimeInterval)interval
         feedback:(void (^)(BOOL generated, CFTimeInterval presentedTime))feedback
       completion:(void (^)(BOOL rendered))completion;
@end

NS_ASSUME_NONNULL_END
