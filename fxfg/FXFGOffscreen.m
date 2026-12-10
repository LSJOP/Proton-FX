#import "FXFGOffscreen.h"
#import "FXFGControl.h"
#import "FXFGPresenter.h"
#import <objc/runtime.h>

@interface FXFGOffscreenLayer : NSObject
@property dispatch_semaphore_t slot;
@property id<MTLTexture> texture;
@property FXFGPresenter *presenter;
@property BOOL failed;
@property uint64_t frame;
@end
@implementation FXFGOffscreenLayer
@end

@interface FXFGOffscreenTarget : NSObject
@property (readonly) id<MTLTexture> texture;
@property FXFGOffscreenLayer *owner;
@property uint64_t frame;
- (void)returnSlot;
@end
@implementation FXFGOffscreenTarget
- (id<MTLTexture>)texture { return _owner.texture; }
- (void)returnSlot {
    @synchronized(self) {
        if (!_owner) return;
        FXFGOffscreenLayer *owner = _owner;
        _owner = nil;
        dispatch_semaphore_signal(owner.slot);
    }
}
- (void)dealloc { [self returnSlot]; }
@end

id fxfg_offscreen_acquire(CAMetalLayer *layer, BOOL *handled) {
    static char key;
    if (!objc_getAssociatedObject(layer, &key) && !fxfg_offscreen_requested()) return nil;
    @synchronized(layer) {
        FXFGOffscreenLayer *state = objc_getAssociatedObject(layer, &key);
        if (state && dispatch_semaphore_wait(state.slot, dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC))) {
            // Do not call stock while a producer or presenter can still use the layer.
            *handled = YES;
            return nil;
        }
        CGSize size = layer.drawableSize;
        BOOL eligible = fxfg_offscreen_requested() && !layer.hidden && layer.superlayer &&
            !layer.framebufferOnly && !layer.presentsWithTransaction && size.width > 0 && size.height > 0;
        if (!state && !eligible) return nil;
        if (state && (!eligible || state.failed || state.texture.width != size.width ||
                      state.texture.height != size.height || state.texture.pixelFormat != layer.pixelFormat ||
                      state.texture.device != layer.device)) {
            [state.presenter stopAndDrain:^{}];
            objc_setAssociatedObject(layer, &key, nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            return nil;
        }
        if (!state) {
            FXFGPresenter *presenter = [[FXFGPresenter alloc] initWithLayer:layer];
            if (!presenter) return nil;
            MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:layer.pixelFormat
                                                                                             width:(NSUInteger)size.width
                                                                                            height:(NSUInteger)size.height
                                                                                         mipmapped:NO];
            desc.storageMode = MTLStorageModePrivate;
            desc.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
            id<MTLTexture> texture = [layer.device newTextureWithDescriptor:desc];
            if (!texture) return nil;
            state = [FXFGOffscreenLayer new];
            state.slot = dispatch_semaphore_create(0);
            state.texture = texture;
            state.presenter = presenter;
            objc_setAssociatedObject(layer, &key, state, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
            fprintf(stderr, "FXFG offscreen extent=%lux%lu format=%lu\n", texture.width, texture.height, texture.pixelFormat);
        }
        FXFGOffscreenTarget *target = [FXFGOffscreenTarget new];
        target.owner = state;
        target.frame = ++state.frame;
        *handled = YES;
        return target;
    }
}

BOOL fxfg_offscreen_submit(id object, id<MTLCommandBuffer> buffer, double duration) {
    if (![object isKindOfClass:FXFGOffscreenTarget.class]) return NO;
    FXFGOffscreenTarget *target = object;
    FXFGOffscreenLayer *state = target.owner;
    uint64_t frame = target.frame;
    BOOL accepted = [state.presenter offerReal:target.texture generated:nil after:buffer
                                 frameInterval:duration
                                      feedback:^(BOOL generated, CFTimeInterval time) {
        (void)generated;
        if (getenv("WMTR_PRESENT_TRACE"))
            fprintf(stderr, "FXFG offscreen real presented=%.9f frame=%llu\n", time, frame);
    } completion:^(BOOL rendered) {
        state.failed = !rendered;
        [target returnSlot];
    }];
    if (!accepted) {
        [buffer addCompletedHandler:^(id<MTLCommandBuffer> done) {
            (void)done;
            state.failed = YES;
            [target returnSlot];
        }];
    }
    return YES;
}
