#import <Foundation/Foundation.h>
#import <QuartzCore/QuartzCore.h>
#import "FXFGPresenter.h"
#include <assert.h>
#include <unistd.h>

// Exercise the production scheduling method with a finite drawable pool and no GPU.
static unsigned acquired,committed,waited,asap,timed,spaced;
static BOOL expireSecond,expireFirst,failGenerated,missingReal;
@interface FakeBuffer : NSObject
@end
@implementation FakeBuffer
- (void)addPresentedHandler:(id)handler { (void)handler; }
- (void)presentDrawable:(id)d atTime:(double)t { (void)d;(void)t;++timed; }
- (void)presentDrawable:(id)d afterMinimumDuration:(double)t { (void)d;assert(t==1./120);++spaced; }
- (void)presentDrawable:(id)d { (void)d;++asap; }
- (void)commit { ++committed; }
- (void)waitUntilCompleted { ++waited; }
- (MTLCommandBufferStatus)status { return MTLCommandBufferStatusCompleted; }
- (double)GPUStartTime { return 0; }
- (double)GPUEndTime { return 0; }
@end
@interface FakeQueue : NSObject
@end
@implementation FakeQueue
- (id)commandBuffer { return [FakeBuffer new]; }
@end
@interface FakeTexture : NSObject
@property(nonatomic,strong) id device;
@end
@implementation FakeTexture
- (NSUInteger)width { return 1920; }
- (NSUInteger)height { return 1080; }
- (MTLPixelFormat)pixelFormat { return MTLPixelFormatBGRA8Unorm; }
@end
@interface FakeLayer : FakeTexture
@end
@implementation FakeLayer
- (BOOL)isHidden { return NO; }
- (BOOL)allowsNextDrawableTimeout { return YES; }
- (BOOL)framebufferOnly { return NO; }
- (BOOL)presentsWithTransaction { return NO; }
- (NSUInteger)maximumDrawableCount { return 3; }
- (CGSize)drawableSize { return CGSizeMake(1920,1080); }
- (id)nextDrawable {
    ++acquired;
    if (acquired==1 && expireFirst) usleep(30000);
    if (acquired==2) { assert(committed==1); if(expireSecond) usleep(40000); if (missingReal) return nil; }
    return [FakeBuffer new];
}
@end
@interface FXFGPresenter (SchedulingTest)
- (BOOL)presentReal:(id)real onLayer:(id)layer generated:(id)generated interval:(double)interval
 deadline:(double)deadline generatedTargetAt:(double)generatedAt realTargetAt:(double)realAt
 producer:(id)producer authorizeGenerated:(BOOL (^)(void))authorize feedback:(void (^)(BOOL,double))feedback;
@end
@interface TestPresenter : FXFGPresenter
@end
@implementation TestPresenter
- (BOOL)encode:(id)source into:(id)drawable buffer:(id)buffer {
    if (failGenerated && acquired==1 && !committed) { failGenerated=NO; return NO; }
    return source && drawable && buffer;
}
@end
int main(void) {
    @autoreleasepool {
        setenv("PROTON_FX_FXFG_IMAGE","1",1);
        for(unsigned scenario=0;scenario<8;++scenario) {
            acquired=committed=waited=asap=timed=spaced=0; expireSecond=scenario==7;
            expireFirst=scenario==1;failGenerated=scenario==2;missingReal=scenario==3;
            TestPresenter *p=[TestPresenter new];[p setValue:[FakeQueue new] forKey:@"queue"];
            FakeLayer *layer=[FakeLayer new];FakeTexture *source=[FakeTexture new];
            layer.device=[NSObject new];source.device=layer.device;
            // In scenario 6 a previously queued endpoint is still in the future.
            if (scenario == 6)
                [p setValue:@(CACurrentMediaTime()+.500) forKey:@"lastImageEndpointAt"];
            double deadline=CACurrentMediaTime()+(scenario==6 ? 1.0 : .020);
            BOOL ok=[p presentReal:(id)source onLayer:(id)layer generated:(scenario == 5 || scenario == 6 ? nil : (id)source) interval:1./60
                deadline:deadline generatedTargetAt:deadline realTargetAt:deadline+.008
                producer:nil authorizeGenerated:^BOOL{ return scenario != 4 || acquired == 0; } feedback:^(BOOL mid,double t){ (void)mid;(void)t; }];
            assert(ok==(scenario!=3));
            assert(acquired==((scenario==0 || scenario==7 || scenario==3)?2:1));
            assert(committed==(scenario==0 || scenario==7?2:1));
            assert(asap==(scenario==1 || scenario==2 || scenario==4 || scenario==5));
            assert(timed==(scenario==0 ? 2 : (scenario==3 || scenario==6 || scenario==7)));
            assert(spaced==(scenario==7));
            assert(waited==1); // A submitted midpoint drains even if the endpoint is unavailable.
        }
        puts("midpoint submitted before second acquisition; expired/failed/revoked midpoint reused for original; failure drains and endpoint order preserved");
    }
}
