#import "FXFGAppleMotion.h"
#import <VideoToolbox/VideoToolbox.h>
#import <VideoToolbox/VTMotionEstimationSession.h>
#import <Vision/Vision.h>

@implementation FXFGVTFlow {
    VTMotionEstimationSessionRef _session;
    size_t _width, _height;
}
- (instancetype)initWithWidth:(uint32_t)width height:(uint32_t)height
                       status:(OSStatus *)status {
    if (!(self = [super init])) return nil;
    *status = VTMotionEstimationSessionCreate(kCFAllocatorDefault, NULL, width, height, &_session);
    if (*status != 0 || !_session) return nil;
    _width=width; _height=height;
    return self;
}
- (void)dealloc {
    if (_session) {
        VTMotionEstimationSessionInvalidate(_session);
        CFRelease(_session);
    }
}
- (NSDictionary *)sourceAttributes {
    CFDictionaryRef attributes = NULL;
    if (VTMotionEstimationSessionCopySourcePixelBufferAttributes(_session, &attributes) != 0) return nil;
    return CFBridgingRelease(attributes);
}
- (OSStatus)submitPrevious:(CVPixelBufferRef)previous current:(CVPixelBufferRef)current
                completion:(FXFGAppleMotionResult)completion {
    return [self submitPrevious:previous current:current expectCurrentReuse:NO completion:completion];
}
- (OSStatus)submitPrevious:(CVPixelBufferRef)previous current:(CVPixelBufferRef)current
         expectCurrentReuse:(BOOL)reuse completion:(FXFGAppleMotionResult)completion {
    if (previous == current || CVPixelBufferGetWidth(previous) != _width ||
        CVPixelBufferGetWidth(current) != _width || CVPixelBufferGetHeight(previous) != _height ||
        CVPixelBufferGetHeight(current) != _height ||
        CVPixelBufferGetPixelFormatType(previous) != CVPixelBufferGetPixelFormatType(current))
        return -50;
    CFRetain(previous);
    CFRetain(current);
    OSStatus status = VTMotionEstimationSessionEstimateMotionVectors(_session, previous, current,
        reuse ? kVTMotionEstimationFrameFlags_CurrentBufferWillBeNextReferenceBuffer : 0,
        NULL, ^(OSStatus result, VTMotionEstimationInfoFlags flags, CFDictionaryRef info,
                    CVPixelBufferRef motion) {
            (void)flags; (void)info;
            completion(result, motion);
            CFRelease(previous);
            CFRelease(current);
        });
    if (status != 0) {
        CFRelease(previous);
        CFRelease(current);
    }
    return status;
}
@end

CVPixelBufferRef fxfg_vision_copy_motion(CVPixelBufferRef previous, CVPixelBufferRef current,
                                       NSError **error) {
    if (previous == current || CVPixelBufferGetWidth(previous) != CVPixelBufferGetWidth(current) ||
        CVPixelBufferGetHeight(previous) != CVPixelBufferGetHeight(current)) return NULL;
    VNGenerateOpticalFlowRequest *req = [[VNGenerateOpticalFlowRequest alloc]
        initWithTargetedCVPixelBuffer:previous options:@{} completionHandler:nil];
    req.outputPixelFormat = kCVPixelFormatType_TwoComponent16Half;
    req.computationAccuracy = VNGenerateOpticalFlowRequestComputationAccuracyMedium;
    VNImageRequestHandler *handler = [[VNImageRequestHandler alloc] initWithCVPixelBuffer:current options:@{}];
    if (![handler performRequests:@[req] error:error]) return NULL;
    VNPixelBufferObservation *observation = (VNPixelBufferObservation *)req.results.firstObject;
    CVPixelBufferRef buffer = observation.pixelBuffer;
    return buffer ? (CVPixelBufferRef)CFRetain(buffer) : NULL;
}

@implementation FXFGAppleColorSurface {
    CVPixelBufferRef _buffer;
    CVMetalTextureRef _wrapper;
}
- (instancetype)initWithCache:(CVMetalTextureCacheRef)cache
                        width:(size_t)width height:(size_t)height luma:(BOOL)luma {
    if (!(self=[super init])) return nil;
    NSDictionary *attrs=@{(__bridge NSString *)kCVPixelBufferIOSurfacePropertiesKey:@{},
        (__bridge NSString *)kCVPixelBufferMetalCompatibilityKey:@YES};
    if (CVPixelBufferCreate(kCFAllocatorDefault,width,height,luma?kCVPixelFormatType_OneComponent8:kCVPixelFormatType_32BGRA,
                            (__bridge CFDictionaryRef)attrs,&_buffer) != kCVReturnSuccess) return nil;
    NSDictionary *usage=@{(__bridge NSString *)kCVMetalTextureUsage:
        @(luma ? MTLTextureUsageShaderWrite : MTLTextureUsageShaderRead)};
    if (CVMetalTextureCacheCreateTextureFromImage(kCFAllocatorDefault,cache,_buffer,
                (__bridge CFDictionaryRef)usage,
                luma?MTLPixelFormatR8Unorm:MTLPixelFormatBGRA8Unorm,width,height,0,&_wrapper) != kCVReturnSuccess) return nil;
    return CVMetalTextureGetTexture(_wrapper) ? self : nil;
}
- (CVPixelBufferRef)pixelBuffer { return _buffer; }
- (BOOL)encodeFrom:(id<MTLTexture>)source on:(id<MTLCommandBuffer>)cb
       lumaPipeline:(id<MTLComputePipelineState>)pipeline {
    id<MTLTexture> output=CVMetalTextureGetTexture(_wrapper);
    if (!source || !output || source.device != output.device || cb.device != source.device ||
        cb.status != MTLCommandBufferStatusNotEnqueued || source.framebufferOnly ||
        source.hazardTrackingMode == MTLHazardTrackingModeUntracked ||
        source.storageMode == MTLStorageModeMemoryless ||
        source.textureType != MTLTextureType2D || source.sampleCount != 1 ||
        source.width != output.width || source.height != output.height ||
        source == output) return NO;
    if (source.pixelFormat != MTLPixelFormatBGRA8Unorm &&
        !(source.pixelFormat == MTLPixelFormatRGB10A2Unorm && output.pixelFormat == MTLPixelFormatR8Unorm))
        return NO;
    if (output.pixelFormat == MTLPixelFormatR8Unorm) {
        if (!pipeline || pipeline.device != source.device ||
            pipeline.maxTotalThreadsPerThreadgroup < 64 ||
            !(source.usage & MTLTextureUsageShaderRead)) return NO;
        id<MTLComputeCommandEncoder> compute=[cb computeCommandEncoder];
        if (!compute) return NO;
        [compute setComputePipelineState:pipeline];
        [compute setTexture:source atIndex:0];
        [compute setTexture:output atIndex:1];
        [compute dispatchThreadgroups:MTLSizeMake((output.width+7)/8,(output.height+7)/8,1)
                 threadsPerThreadgroup:MTLSizeMake(8,8,1)];
        [compute endEncoding];
        return YES;
    }
    id<MTLBlitCommandEncoder> blit=[cb blitCommandEncoder];
    if (!blit) return NO;
    [blit copyFromTexture:source sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
               sourceSize:MTLSizeMake(source.width,source.height,1) toTexture:output
        destinationSlice:0 destinationLevel:0 destinationOrigin:MTLOriginMake(0,0,0)];
    [blit endEncoding];
    return YES;
}
- (void)dealloc {
    if(_wrapper) CFRelease(_wrapper);
    if(_buffer) CFRelease(_buffer);
}
@end

CVMetalTextureRef fxfg_copy_apple_motion_texture(CVMetalTextureCacheRef cache, CVPixelBufferRef buffer) {
    if (CVPixelBufferIsPlanar(buffer)) return NULL;
    MTLPixelFormat format;
    switch (CVPixelBufferGetPixelFormatType(buffer)) {
    case kCVPixelFormatType_TwoComponent16Half: format = MTLPixelFormatRG16Float; break;
    case kCVPixelFormatType_TwoComponent32Float: format = MTLPixelFormatRG32Float; break;
    default: return NULL;
    }
    CVMetalTextureRef texture = NULL;
    NSDictionary *usage=@{(__bridge NSString *)kCVMetalTextureUsage:@(MTLTextureUsageShaderRead)};
    CVReturn result = CVMetalTextureCacheCreateTextureFromImage(kCFAllocatorDefault, cache, buffer,
        (__bridge CFDictionaryRef)usage, format, CVPixelBufferGetWidth(buffer), CVPixelBufferGetHeight(buffer), 0, &texture);
    if (result == kCVReturnSuccess) return texture;
    if (texture) CFRelease(texture);
    return NULL;
}
