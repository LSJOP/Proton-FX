#import "FXFGInterpolator.h"
#import <MetalFX/MetalFX.h>
#include <math.h>

static BOOL usable(id<MTLTexture> texture, id<MTLDevice> device, NSUInteger width,
                   NSUInteger height, MTLPixelFormat format, MTLTextureUsage usage) {
    return texture && texture.device == device && texture.textureType == MTLTextureType2D &&
           texture.pixelFormat == format && texture.width == width && texture.height == height &&
           (texture.usage & usage) == usage && texture.storageMode != MTLStorageModeMemoryless &&
           texture.hazardTrackingMode != MTLHazardTrackingModeUntracked;
}

@implementation FXFGInterpolator {
    id<MTLFXFrameInterpolator> _interpolator;
    id<MTLTexture> _output;
    BOOL _hasEncodedHistory;
}

- (instancetype)initWithColor:(id<MTLTexture>)color
                        depth:(id<MTLTexture>)depth
                       motion:(id<MTLTexture>)motion {
    self = [super init];
    id<MTLDevice> device = color.device;
    if (!self || !device || !depth || !motion ||
        ![MTLFXFrameInterpolatorDescriptor supportsDevice:device]) return nil;

    MTLFXFrameInterpolatorDescriptor *descriptor = [MTLFXFrameInterpolatorDescriptor new];
    descriptor.colorTextureFormat = color.pixelFormat;
    descriptor.outputTextureFormat = color.pixelFormat;
    descriptor.depthTextureFormat = depth.pixelFormat;
    descriptor.motionTextureFormat = motion.pixelFormat;
    descriptor.inputWidth = depth.width;
    descriptor.inputHeight = depth.height;
    descriptor.outputWidth = color.width;
    descriptor.outputHeight = color.height;

    _interpolator = [descriptor newFrameInterpolatorWithDevice:device];
    if (!_interpolator ||
        !usable(color, device, color.width, color.height, color.pixelFormat, _interpolator.colorTextureUsage) ||
        !usable(depth, device, depth.width, depth.height, depth.pixelFormat, _interpolator.depthTextureUsage) ||
        !usable(motion, device, depth.width, depth.height, motion.pixelFormat, _interpolator.motionTextureUsage))
        return nil;

    MTLTextureDescriptor *output = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:color.pixelFormat
                                                                                     width:color.width
                                                                                    height:color.height
                                                                                 mipmapped:NO];
    output.storageMode = MTLStorageModePrivate;
    output.usage = _interpolator.outputTextureUsage | MTLTextureUsageShaderRead;
    _output = [device newTextureWithDescriptor:output];
    _output.label = @"FXFG MetalFX interpolation";
    return _output ? self : nil;
}

- (id<MTLTexture>)encodeOn:(id<MTLCommandBuffer>)commandBuffer
            previousColor:(id<MTLTexture>)previousColor
             currentColor:(id<MTLTexture>)currentColor
                    depth:(id<MTLTexture>)depth
                   motion:(id<MTLTexture>)motion
                   camera:(FXFGCamera)camera
                deltaTime:(float)deltaTime
             resetHistory:(BOOL)resetHistory {
    id<MTLDevice> device = _output.device;
    id<MTLFXFrameInterpolator> fx = _interpolator;
    // Require explicit camera and motion metadata. A guessed projection or a missing input
    // would produce a drawable without establishing that it interpolates the intended pair.
    if (!commandBuffer || commandBuffer.device != device || previousColor == currentColor ||
        previousColor == _output || currentColor == _output ||
        !usable(previousColor, device, _output.width, _output.height, fx.colorTextureFormat, fx.colorTextureUsage) ||
        !usable(currentColor, device, _output.width, _output.height, fx.colorTextureFormat, fx.colorTextureUsage) ||
        !usable(depth, device, fx.inputWidth, fx.inputHeight, fx.depthTextureFormat, fx.depthTextureUsage) ||
        !usable(motion, device, fx.inputWidth, fx.inputHeight, fx.motionTextureFormat, fx.motionTextureUsage) ||
        !isfinite(deltaTime) || deltaTime <= 0 ||
        !isfinite(camera.nearPlane) || camera.nearPlane <= 0 ||
        !isfinite(camera.farPlane) || camera.farPlane <= camera.nearPlane ||
        !isfinite(camera.verticalFOV) || camera.verticalFOV <= 0 || camera.verticalFOV >= 180 ||
        !isfinite(camera.aspectRatio) || camera.aspectRatio <= 0 ||
        !isfinite(camera.motionVectorScale.x) || camera.motionVectorScale.x == 0 ||
        !isfinite(camera.motionVectorScale.y) || camera.motionVectorScale.y == 0 ||
        !isfinite(camera.jitter.x) || !isfinite(camera.jitter.y)) {
        _hasEncodedHistory = NO;
        return nil;
    }

    BOOL seed = resetHistory || !_hasEncodedHistory;
    fx.colorTexture = currentColor;
    fx.prevColorTexture = previousColor;
    fx.depthTexture = depth;
    fx.motionTexture = motion;
    fx.outputTexture = _output;
    fx.nearPlane = camera.nearPlane;
    fx.farPlane = camera.farPlane;
    fx.fieldOfView = camera.verticalFOV;
    fx.aspectRatio = camera.aspectRatio;
    fx.depthReversed = camera.reversedDepth;
    fx.jitterOffsetX = camera.jitter.x;
    fx.jitterOffsetY = camera.jitter.y;
    fx.motionVectorScaleX = camera.motionVectorScale.x;
    fx.motionVectorScaleY = camera.motionVectorScale.y;
    fx.deltaTime = deltaTime;
    fx.shouldResetHistory = seed;
    [fx encodeToCommandBuffer:commandBuffer];
    _hasEncodedHistory = YES;
    return seed ? nil : _output;
}

@end
