// Small, non-activating macOS display probe. No VM, offscreen emulation or game.
#import <AppKit/AppKit.h>
#import "FXFGPresenter.h"
#include <assert.h>
#include <unistd.h>
@interface DelayedLayer : CAMetalLayer
@property(nonatomic) unsigned acquireCount;
@property(nonatomic) unsigned delay;
@end
@implementation DelayedLayer
- (id<CAMetalDrawable>)nextDrawable {
    if (++_acquireCount==2 && _delay) usleep(_delay);
    return [super nextDrawable];
}
@end
@interface FXFGPresenter (Test)
- (BOOL)presentReal:(id)real onLayer:(id)layer generated:(id)generated interval:(double)interval
 deadline:(double)deadline generatedTargetAt:(double)generatedAt realTargetAt:(double)realAt
 producer:(id)producer authorizeGenerated:(BOOL (^)(void))authorize feedback:(void (^)(BOOL,double))feedback;
@end
static void fill(id<MTLCommandBuffer> c,id<MTLTexture> t) {
    MTLRenderPassDescriptor *p=[MTLRenderPassDescriptor renderPassDescriptor];
    p.colorAttachments[0].texture=t;
    p.colorAttachments[0].loadAction=MTLLoadActionClear;
    p.colorAttachments[0].clearColor=MTLClearColorMake(.03,.07,.12,1);
    p.colorAttachments[0].storeAction=MTLStoreActionStore;
    [[c renderCommandEncoderWithDescriptor:p] endEncoding];
}
static void run(DelayedLayer *layer, NSWindow *window, NSWindow *cover) {
    id<MTLCommandQueue> q=[layer.device newCommandQueue];
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:layer.pixelFormat width:192 height:108 mipmapped:NO];
    d.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
    id<MTLTexture> src=[layer.device newTextureWithDescriptor:d];
    id<MTLCommandBuffer> setup=[q commandBuffer];fill(setup,src);[setup commit];[setup waitUntilCompleted];
    // Include cold compositor receipts separately. Run the same queue
    // under sustained display once the layer has been made visible.
    for(unsigned i=0;i<6;++i) @autoreleasepool {
        id<CAMetalDrawable> draw=[layer nextDrawable];assert(draw);
        id<MTLCommandBuffer> c=[q commandBuffer];fill(c,draw.texture);
        [draw addPresentedHandler:^(id<MTLDrawable> shown){
            printf("-1,%u,cold,%.9f\n",i,shown.presentedTime);
        }];
        [c presentDrawable:draw];[c commit];usleep(16667);
    }
    unsigned delays[]={34454,17671,15040,22888};
    double leads[]={21.72,17.54,10.83,19.15};
    for(unsigned n=0;n<4;++n) @autoreleasepool {
        dispatch_sync(dispatch_get_main_queue(), ^{
            if(n==1) [cover orderFrontRegardless];
            if(n==2) [cover orderOut:nil];
        });
        if(cover && (n==1 || n==2)) usleep(150000);
        dispatch_sync(dispatch_get_main_queue(), ^{
            fprintf(stderr,"%.9f group=%u visible=%d cover=%d\n",CACurrentMediaTime(),n,
                !!(window.occlusionState & NSWindowOcclusionStateVisible),cover.isVisible);
        });
        FXFGPresenter *p=[[FXFGPresenter alloc] initWithLayer:layer];assert(p);
        [FXFGPresenter endHandoff:layer];
        layer.acquireCount=0;layer.delay=delays[n];
        double base=CACurrentMediaTime()+leads[n]*.001;
        for(unsigned i=0;i<7;++i) @autoreleasepool {
            double at=i ? fmax(CACurrentMediaTime()+.014,base+.034+(i-1)/60.) : base;
            BOOL ok=[p presentReal:src onLayer:layer generated:src interval:1./60 deadline:at-1./240
                generatedTargetAt:at-1./120 realTargetAt:at producer:nil authorizeGenerated:^BOOL{return YES;}
                feedback:^(BOOL g,double t){printf("%u,%u,%s,%.9f\n",n,i,g?"mid":"real",t);}];
            assert(ok);
            if(i>0 && i<6) usleep(14000);
        }
        [FXFGPresenter beginHandoff:layer];
        for(unsigned i=0;i<8;++i) @autoreleasepool {
            id<CAMetalDrawable> draw=[layer nextDrawable];assert(draw);
            id<MTLCommandBuffer> c=[q commandBuffer];fill(c,draw.texture);
            [draw addPresentedHandler:^(id<MTLDrawable> shown){
                printf("%u,%u,stock,%.9f\n",n,i,shown.presentedTime);
            }];
            BOOL active=[FXFGPresenter scheduleHandoff:draw on:c minimumDuration:1./120];
            if(!active) [c presentDrawable:draw];
            fprintf(stderr,"%.9f group=%u stock=%u timed=%d\n",CACurrentMediaTime(),n,i,active);
            [c commit];usleep(i==0?8200:16667);
        }
        assert(![FXFGPresenter handoffActive:layer]);usleep(60000);
    }
}
int main(int argc, const char **argv) {
 @autoreleasepool {
    setenv("PROTON_FX_FXFG_IMAGE","1",1);
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
    NSWindow *w=[[NSWindow alloc]initWithContentRect:NSMakeRect(48,80,192,108) styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
    w.ignoresMouseEvents=YES;w.releasedWhenClosed=NO;
    // Default remains the floating probe. Compare ordinary vs occluded
    // with the same window level and the same underlying presentation code.
    NSWindow *cover=nil;
    if(argc==1) w.level=NSFloatingWindowLevel;
    else if(!strcmp(argv[1],"cover")) {
        cover=[[NSWindow alloc]initWithContentRect:NSInsetRect(w.frame,-4,-4)
            styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
        cover.opaque=YES; cover.backgroundColor=NSColor.darkGrayColor;
        cover.ignoresMouseEvents=YES;cover.releasedWhenClosed=NO;
        cover.level=NSFloatingWindowLevel;
    } else if(strcmp(argv[1],"plain")) return 2;
    [NSNotificationCenter.defaultCenter addObserverForName:NSWindowDidChangeOcclusionStateNotification
        object:w queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
            NSWindow *window=note.object;
            fprintf(stderr,"%.9f visible=%d\n",CACurrentMediaTime(),
                !!(window.occlusionState & NSWindowOcclusionStateVisible));
        }];
    w.contentView.wantsLayer=YES;
    DelayedLayer *l=[DelayedLayer layer];l.device=MTLCreateSystemDefaultDevice();
    l.frame=w.contentView.bounds;l.drawableSize=CGSizeMake(192,108);
    l.maximumDrawableCount=3;l.allowsNextDrawableTimeout=YES;l.framebufferOnly=NO;
    [w.contentView.layer addSublayer:l];[w orderFrontRegardless];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,200*NSEC_PER_MSEC),dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^{
        fprintf(stderr,"%.9f start\n",CACurrentMediaTime());
        run(l,w,cover);fprintf(stderr,"%.9f end\n",CACurrentMediaTime());dispatch_async(dispatch_get_main_queue(),^{[w orderOut:nil];[NSApp terminate:nil];});
    });
    [NSApp run];
 }
}
