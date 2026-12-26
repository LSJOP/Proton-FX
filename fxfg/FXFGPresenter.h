#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

NS_ASSUME_NONNULL_BEGIN

// One owner per layer. Before handing back to stock, stop offers and wait for the
// completion of the accepted offer. The owner configures three drawables and timeout.
@interface FXFGPresenter : NSObject
// Per-layer, finite transition back to direct presentation.
+ (void)beginHandoff:(CAMetalLayer *)layer;
+ (void)endHandoff:(CAMetalLayer *)layer;
+ (BOOL)handoffActive:(CAMetalLayer *)layer;
+ (BOOL)scheduleHandoff:(id<CAMetalDrawable>)drawable on:(id<MTLCommandBuffer>)buffer
        minimumDuration:(CFTimeInterval)duration;
// Schedule an already acquired WMTR drawable. Ownership ends at submission on the
// original command buffer. Caller uses stock Present if this method returns NO.
+ (BOOL)scheduleAcquiredReal:(id<CAMetalDrawable>)drawable
                          on:(id<MTLCommandBuffer>)buffer
             minimumDuration:(CFTimeInterval)duration
                       timed:(BOOL)timed;

- (nullable instancetype)initWithLayer:(CAMetalLayer *)layer;
// Permanently close this presenter generation. The callback runs on the present
// queue after any accepted interval finishes; the owner may then restore stock.
- (void)stopAndDrain:(dispatch_block_t)drained;

// Source textures stay immutable until completion. A nil generated texture submits
// only the real frame. A rejected offer leaves both textures with the producer.
- (BOOL)offerReal:(id<MTLTexture>)real
        generated:(nullable id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer
    frameInterval:(CFTimeInterval)interval
         feedback:(void (^)(BOOL generated, CFTimeInterval presentedTime))feedback
       completion:(void (^)(BOOL rendered))completion;
// Optional deadline is on the Mach/CACurrentMediaTime clock; zero disables it.
- (BOOL)offerReal:(id<MTLTexture>)real
        generated:(nullable id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer
    frameInterval:(CFTimeInterval)interval latestGeneratedAt:(CFTimeInterval)deadline
         feedback:(void (^)(BOOL generated, CFTimeInterval presentedTime))feedback
       completion:(void (^)(BOOL rendered))completion;
// Absolute targets and the admission deadline use the same host clock.
// With no endpoint, the original frame retains minimum-duration pacing.
- (BOOL)offerReal:(id<MTLTexture>)real
        generated:(nullable id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer
    frameInterval:(CFTimeInterval)interval latestGeneratedAt:(CFTimeInterval)deadline
  generatedTargetAt:(CFTimeInterval)generatedAt realTargetAt:(CFTimeInterval)realAt
         feedback:(void (^)(BOOL generated, CFTimeInterval presentedTime))feedback
       completion:(void (^)(BOOL rendered))completion;
// Live host paths must supply a predicate rechecked on the present queue.
- (BOOL)offerReal:(id<MTLTexture>)real
        generated:(nullable id<MTLTexture>)generated
            after:(id<MTLCommandBuffer>)producer
    frameInterval:(CFTimeInterval)interval latestGeneratedAt:(CFTimeInterval)deadline
  generatedTargetAt:(CFTimeInterval)generatedAt realTargetAt:(CFTimeInterval)realAt
authorizeGenerated:(BOOL (^ _Nullable)(void))authorize
         feedback:(void (^)(BOOL generated, CFTimeInterval presentedTime))feedback
       completion:(void (^)(BOOL rendered))completion;
@end

NS_ASSUME_NONNULL_END
