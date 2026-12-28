#import <Foundation/Foundation.h>
#import <CoreVideo/CoreVideo.h>
#import <Metal/Metal.h>

NS_ASSUME_NONNULL_BEGIN
typedef void (^FXFGAppleMotionResult)(OSStatus status, CVPixelBufferRef _Nullable motion);
// Input buffers are immutable until completion and must not be read by Apple
// before the producing Metal work completes. Neither backend runs on WMTR's thread.
API_AVAILABLE(macos(26.0))
@interface FXFGVTFlow : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (nullable instancetype)initWithWidth:(uint32_t)width height:(uint32_t)height
                                status:(OSStatus *)status;
// Caller submits serially; completion can be asynchronous or inline.
// Immediate failure means no completion. Motion is borrowed for the callback.
- (OSStatus)submitPrevious:(CVPixelBufferRef)previous current:(CVPixelBufferRef)current
                completion:(FXFGAppleMotionResult)completion;
// A session hint only. Never substitutes for checking the next texture loan.
- (OSStatus)submitPrevious:(CVPixelBufferRef)previous current:(CVPixelBufferRef)current
         expectCurrentReuse:(BOOL)reuse completion:(FXFGAppleMotionResult)completion;
- (nullable NSDictionary *)sourceAttributes;
@end

// Worker-only synchronous Vision reference route. Returned buffer is retained.
CVPixelBufferRef _Nullable fxfg_vision_copy_motion(CVPixelBufferRef previous,
    CVPixelBufferRef current, NSError **error) CF_RETURNS_RETAINED;

// Encode one GPU copy from a private BGRA8Unorm frame to an IOSurface-backed
// CV buffer, or convert normalized BGRA8/RGB10A2 into the provider luma plane. If the caller already owns a suitable CV buffer, reuse it instead.
// Retain surface and wrapper together until GPU completion; do not call either
// provider before successful producer completion. Luma mode uses the fxfg_color_luma compute pipeline, not an NV12 conversion.
@interface FXFGAppleColorSurface : NSObject
- (instancetype)init NS_UNAVAILABLE;
- (nullable instancetype)initWithCache:(CVMetalTextureCacheRef)cache
                                 width:(size_t)width height:(size_t)height
                                luma:(BOOL)luma;
@property(nonatomic, readonly) CVPixelBufferRef pixelBuffer;
- (BOOL)encodeFrom:(id<MTLTexture>)source on:(id<MTLCommandBuffer>)cb
       lumaPipeline:(nullable id<MTLComputePipelineState>)pipeline;
@end

// Map known nonplanar two-component float output without copying. The
// caller retains both the pixel buffer and the returned texture wrapper until
// all GPU uses finish. Unknown layout returns NULL instead of reinterpreting.
CVMetalTextureRef _Nullable fxfg_copy_apple_motion_texture(CVMetalTextureCacheRef cache,
    CVPixelBufferRef buffer) CF_RETURNS_RETAINED;
NS_ASSUME_NONNULL_END
