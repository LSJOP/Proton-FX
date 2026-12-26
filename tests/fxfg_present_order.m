#import <Foundation/Foundation.h>
#import <QuartzCore/QuartzCore.h>
#import "FXFGPresenter.h"
#include <assert.h>
#include <unistd.h>
// Build the mock and Presenter together with -DCACurrentMediaTime=FXFGReplayClock
// for exact trace replay, independent of scheduler timer coalescing.
#ifdef CACurrentMediaTime
static double testTime=100;
CFTimeInterval FXFGReplayClock(void) { return testTime; }
static void pauseFor(double seconds) { testTime+=seconds; }
#else
#include <mach/mach_time.h>

static void pauseFor(double seconds) {
    mach_timebase_info_data_t info;
    mach_timebase_info(&info);
    mach_wait_until(mach_absolute_time()+(uint64_t)(seconds*1e9*info.denom/info.numer));
}

#endif
// Exercise the production scheduling method with a finite drawable pool and no GPU.
static unsigned acquired,committed,waited,asap,timed,spaced;
static useconds_t delayUS=40000;
static BOOL expireSecond,expireFirst,failGenerated,missingReal;
@class FakeBuffer;
static NSMutableArray<FakeBuffer *> *pending;
@interface FakeBuffer : NSObject
@property(nonatomic,copy) void (^handler)(FakeBuffer *);
@property(nonatomic,strong) FakeBuffer *drawable;
@property(nonatomic) double presentedTime, target, minimum;
@end
@implementation FakeBuffer
- (void)addPresentedHandler:(id)handler { self.handler=handler; }
- (void)presentDrawable:(id)d atTime:(double)t { self.drawable=d;self.target=t;++timed; }
- (void)presentDrawable:(id)d afterMinimumDuration:(double)t { self.drawable=d;self.minimum=t;assert(t==1./120);++spaced; }
- (void)presentDrawable:(id)d { self.drawable=d;++asap; }
- (void)commit { ++committed; [pending addObject:self]; }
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
- (id)superlayer { return self; }
- (BOOL)isHidden { return NO; }
- (BOOL)allowsNextDrawableTimeout { return YES; }
- (BOOL)framebufferOnly { return NO; }
- (BOOL)presentsWithTransaction { return NO; }
- (NSUInteger)maximumDrawableCount { return 3; }
- (CGSize)drawableSize { return CGSizeMake(1920,1080); }
- (id)nextDrawable {
    ++acquired;
    if (acquired==1 && expireFirst) pauseFor(.030);
    if (acquired==2) { assert(committed==1); if(expireSecond) pauseFor(delayUS*1e-6); if (missingReal) return nil; }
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
// Script display callbacks separately from commits. This tests identity and
// ordering through the real Presenter closures, not Metal display timing.
static void recovery(void) {
    pending=[NSMutableArray array];
    TestPresenter *p=[TestPresenter new]; [p setValue:[FakeQueue new] forKey:@"queue"];
    FakeLayer *layer=[FakeLayer new]; FakeTexture *source=[FakeTexture new];
    layer.device=[NSObject new]; source.device=layer.device;
    const double tick=1./120, start=CACurrentMediaTime()+.020;
    __block unsigned callbacks=0;
    double shown[10]={0};
    double *times=shown;
    double resumed=0;
    for (unsigned i=0;i<5;i++) {
        acquired=committed=waited=asap=timed=spaced=0;
        expireSecond=i==0;
        // The blocked second drawable makes the next midpoint stale too.
        double mid=start+2*i*tick;
        if (i==2) resumed=fmax(mid,CACurrentMediaTime()+.020);
        if (i>=2) mid=resumed+2*(i-2)*tick;
        assert([p presentReal:(id)source onLayer:(id)layer generated:(id)source interval:2*tick
            deadline:mid generatedTargetAt:mid realTargetAt:mid+tick producer:nil
            authorizeGenerated:^BOOL{ return YES; } feedback:^(BOOL generated,double time) {
                unsigned k=2*i+!generated;
                assert(times[k]==0); times[k]=time; ++callbacks;
            }]);
        assert(waited==1 && spaced==(i==0));
        if (i==1) {
            assert(acquired==1 && committed==1 && !spaced);
            assert(pending.lastObject.target>mid);
        } else if(i>=2) {
            assert(committed==2 && pending.lastObject.target>pending[pending.count-2].target);
        } else {
            assert(committed==2 && acquired==2 && pending[pending.count-2].target==mid);
            assert(pending.lastObject.minimum==tick);
        }
    }
    assert(pending.count==9);
    for (NSInteger j=8;j>=0;--j) {
        FakeBuffer *d=pending[j].drawable;
        d.presentedTime=start+j*tick;
        d.handler(d);
    }
    assert(callbacks==9 && !times[2]);
    for(unsigned i=0;i<10;++i)
        if(i!=2) assert(times[i]==start+(i-(i>2))*tick);
    pending=nil;
    puts("one late pair, stale midpoint skipped, five originals, three recovered pairs, nine reversed synthetic receipts");
}
// Measured offsets relative to each late endpoint (ms). The next
// midpoint was still eligible at commit, before the old real callback.
static void replay(void) {
    // Delay, trigger lead, then each successor's actual commit offset,
    // nominal target and historical previous display, all in milliseconds.
    const double records[][12]={
        {6080,34.454,21.72,22.676,34.615,36.870,45.558,51.282,53.536,64.606,69.119,70.203},
        {10294,22.888,19.15,26.359,25.718,38.068,42.310,53.708,54.735,60.194,70.650,71.401},
        {6738,17.671,17.54,10.985,22.051,35.037,36.109,46.919,51.704,53.941,65.940,68.370},
        {16210,15.040,10.83,16.767,25.995,41.742,43.082,51.222,66.742,59.503,72.764,83.409}};
    for(unsigned n=0;n<4;n++) {
        const double *r=records[n]; assert(r[4]<r[5]);
        TestPresenter *p=[TestPresenter new];[p setValue:[FakeQueue new] forKey:@"queue"];
        FakeLayer *layer=[FakeLayer new]; FakeTexture *source=[FakeTexture new];
        layer.device=[NSObject new];source.device=layer.device;
        delayUS=(useconds_t)llround(1000*r[1]);
        double t=CACurrentMediaTime()+r[2]/1000,step=1./120;
        pending=[NSMutableArray array];
        for (unsigned i=0;i<5;i++) {
            acquired=committed=waited=asap=timed=spaced=0;
            expireSecond=i==0;
            double mid=t-step;
            if(i>0 && i<4) {
                double pause=t+r[3*i]/1000-CACurrentMediaTime();
                if (pause>0) pauseFor(pause);
                mid=t+r[3*i+1]/1000;
                if(i==2) {
                    pending[1].drawable.presentedTime=t+r[5]/1000;
                    pending[1].drawable.handler(pending[1].drawable);
                }
            }
            if (i==4) {
                mid=t+.120; // source clock caught up
                pending[7].drawable.presentedTime=t+.096;
                pending[7].drawable.handler(pending[7].drawable);
                // A late older callback cannot displace the newer anchor.
                pending[3].drawable.presentedTime=t+.116;
                pending[3].drawable.handler(pending[3].drawable);
            }
            assert([p presentReal:(id)source onLayer:(id)layer generated:(id)source interval:2*step
                deadline:mid+.004 generatedTargetAt:mid realTargetAt:mid+step producer:nil
                authorizeGenerated:^BOOL{ return YES; } feedback:^(BOOL gen,double at){(void)gen;(void)at;}]);
            assert(committed==2 && waited==1 && spaced==(i==0));
            if(i>1) {
                assert(pending[2*i].target>=pending[2*i-1].target+step-1e-8);
                assert(pending[2*i+1].target>=pending[2*i].target+step-1e-8);
                if(i==4)assert(pending[2*i].target==mid);
            }
            if(i>0 && i<4) {
                double margin=(pending[2*i].target-t)*1000-r[3*i+2];
                assert(margin>0 && pending[2*i+1].target==pending[2*i].target+step);
                printf("%.0f +%u original display to new target margin %.3f ms\n",r[0],i,margin);
            }
        }
        assert(pending.count==10);
        [FXFGPresenter beginHandoff:(id)layer];
        assert(![FXFGPresenter handoffActive:(id)[FakeLayer new]]);
        assert([FXFGPresenter handoffActive:(id)layer] && [FXFGPresenter handoffActive:(id)layer]);
        pauseFor(.076);
        assert(![FXFGPresenter handoffActive:(id)layer]);
        [FXFGPresenter beginHandoff:(id)layer];
        [FXFGPresenter endHandoff:(id)layer];
        assert(![FXFGPresenter handoffActive:(id)layer]);
        printf("replay %.0f delay %.3f ms, ordered rebased successors, absolute recovery, isolated handoff window\n",r[0],r[1]);
        pending=nil;
    }
}
@interface DirectBuffer : FakeBuffer
@property(nonatomic,strong) FakeLayer *layer;
@end
@implementation DirectBuffer
- (id)texture { return self; }
- (id)device { return self.layer.device; }
- (MTLCommandBufferStatus)status { return MTLCommandBufferStatusNotEnqueued; }
@end

static DirectBuffer *direct(FakeLayer *l,BOOL timed) {
    DirectBuffer *d=[DirectBuffer new],*c=[DirectBuffer new]; d.layer=c.layer=l;
    BOOL adopted=[FXFGPresenter scheduleHandoff:(id)d on:(id)c minimumDuration:1./120];
    assert(adopted==timed && (c.drawable==d)==timed);
    return d;
}
#ifdef CACurrentMediaTime
static void pendingRecovery(void) {
    TestPresenter *p=[TestPresenter new];[p setValue:[FakeQueue new] forKey:@"queue"];
    FakeLayer *l=[FakeLayer new]; FakeTexture *src=[FakeTexture new];
    src.device=l.device=[NSObject new];
    pending=[NSMutableArray array];
    double step=1./120;
    for(unsigned i=0;i<8;i++) {
        acquired=committed=waited=asap=timed=spaced=0;
        expireSecond=i==0;delayUS=22888;
        if(i==7) {
            FakeBuffer *d=pending.lastObject.drawable;
            d.presentedTime=CACurrentMediaTime();
            d.handler(d);
        }
        // After initial catch-up, another short lead arrives with no
        // original receipt yet. The stale queue must not be forgotten.
        double mid=CACurrentMediaTime()+(i==0?.010:i==6?.005:.035);
        assert([p presentReal:(id)src onLayer:(id)l generated:(id)src interval:2*step
            deadline:mid+.004 generatedTargetAt:mid realTargetAt:mid+step producer:nil
            authorizeGenerated:^BOOL{ return YES; } feedback:^(BOOL gen,double at){(void)gen;(void)at;}]);
        assert(committed==2 && waited==1);
        if(i==6) assert(pending[2*i].target>=CACurrentMediaTime()+step);
        if(i==7) assert(pending[2*i].target==mid);
        pauseFor(.018);
    }
    pending=nil;
    puts("late +6 short lead preserved after nominal catch-up with pending receipt");
}
#endif

static void handoffTail(void) {
    FakeLayer *l=[FakeLayer new]; l.device=[NSObject new];
    // 5500 queued at +65.79 ms, first ASAP at +82.35 ms, feedback +99.24 ms.
    [FXFGPresenter beginHandoff:(id)l];
    DirectBuffer *first=direct(l,YES);
    pauseFor(.06579);
    DirectBuffer *tail=direct(l,YES);
    pauseFor(.01656);
    first.presentedTime=CACurrentMediaTime();first.handler(first);
    DirectBuffer *next=direct(l,YES);
    pauseFor(.01689);
    tail.presentedTime=0;tail.handler(tail);
    assert([FXFGPresenter handoffActive:(id)l]);
    next.presentedTime=CACurrentMediaTime();next.handler(next);
    direct(l,NO);
    [FXFGPresenter beginHandoff:(id)l];
    DirectBuffer *old=direct(l,YES);
    [FXFGPresenter endHandoff:(id)l];
    [FXFGPresenter beginHandoff:(id)l];
    DirectBuffer *current=direct(l,YES);
    old.presentedTime=CACurrentMediaTime();old.handler(old);
    current.presentedTime=0;current.handler(current);
    pauseFor(.080);
    assert([FXFGPresenter handoffActive:(id)l]);
    pauseFor(.030);
    direct(l,NO);
    puts("5500 queued tail: no ASAP overtake, delayed and zero receipts isolated, bounded release");
}
int main(void) {
    @autoreleasepool {
        setenv("PROTON_FX_FXFG_IMAGE","1",1);
        handoffTail();
#ifdef CACurrentMediaTime
        pendingRecovery();
        delayUS=40000;
#endif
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
        recovery(); replay();
        puts("midpoint submitted before second acquisition; expired/failed/revoked midpoint reused for original; failure drains and endpoint order preserved");
    }
}
