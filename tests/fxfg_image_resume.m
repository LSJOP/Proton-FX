// Run with the matching DEV host and metallib. Never opens a game or a window.
#import "FXFGImageInput.h"
#import <QuartzCore/QuartzCore.h>
#include <assert.h>
#include <unistd.h>
#include <stdatomic.h>

static FXFGTextureStamp stamp(uint64_t frame) {
    return (FXFGTextureStamp){{1,1,1,1},frame,1+(frame&1),1920,1080};
}

int main(int argc, char **argv) {
    @autoreleasepool {
        assert(argc==2);
        setenv("PROTON_FX_FXFG_INPUT_LIBRARY",argv[1],1);
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> queue=[device newCommandQueue];
        MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm
            width:1920 height:1080 mipmapped:NO];
        d.storageMode=MTLStorageModePrivate;
        d.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
        NSArray *colors=@[[device newTextureWithDescriptor:d],[device newTextureWithDescriptor:d]];
        FXFGImageInput *input=[[FXFGImageInput alloc] initWithQueue:queue color:colors[0]];
        assert(input);
        for (unsigned i=1;i<=12;i++) @autoreleasepool {
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
            pass.colorAttachments[0].texture=colors[i&1];
            pass.colorAttachments[0].loadAction=MTLLoadActionClear;
            pass.colorAttachments[0].storeAction=MTLStoreActionStore;
            double color=i>=10 ? .9 : .1;
            pass.colorAttachments[0].clearColor=MTLClearColorMake(color,color,color,1);
            [[cb renderCommandEncoderWithDescriptor:pass] endEncoding];
            if (i==1) { [cb commit]; [cb waitUntilCompleted]; continue; }
            // Withdraw admission while a valid offer is awaiting its GPU source.
            dispatch_semaphore_t done=dispatch_semaphore_create(0);
            __block atomic_bool authorized;
            atomic_init(&authorized,true);
            __block BOOL generated=NO;
            if (i==7) usleep(280000);
            BOOL accepted=[input encodeOn:cb previous:colors[1-(i&1)] current:colors[i&1]
                pair:(FXFGOffscreenColors){stamp(i-1),stamp(i)} deadline:CACurrentMediaTime()+2
                authorized:^BOOL{ return atomic_load(&authorized); }
                completion:^(id<MTLCommandBuffer> output,id<MTLTexture> texture) {
                    generated=texture!=nil;
                    [output addCompletedHandler:^(id<MTLCommandBuffer> drained) {
                        assert(drained.status==MTLCommandBufferStatusCompleted);
                        dispatch_semaphore_signal(done);
                    }];
                }];
            if (i==4) atomic_store(&authorized,false);
            [cb commit];
            if (!accepted) {
                [cb waitUntilCompleted];
                assert(i==7 && cb.status==MTLCommandBufferStatusCompleted);
            } else {
                assert(!dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,4*NSEC_PER_SEC)));
            }
            printf("frame %u offer %d generated %d\n",i,accepted,generated);
            assert(generated==(i==3 || i==6 || i==9 || i==12));
        }
    }
    return 0;
}
