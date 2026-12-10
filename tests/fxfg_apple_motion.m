#import "../fxfg/FXFGAppleMotion.h"
#import <dispatch/dispatch.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

static int W=1472, H=960;
static BOOL uniqueScene;
static float hashValue(int x, int y) {
    uint32_t h = (uint32_t)x*0x1f123bb5u ^ (uint32_t)y*0x5f356495u;
    h ^= h>>16; h *= 0x7feb352du; h ^= h>>15; h *= 0x846ca68bu; h ^= h>>16;
    return (float)(h&65535u)/65535.f;
}
static float lattice(int x,int y,int spacing) {
    float fx=(float)x/(float)spacing, fy=(float)y/(float)spacing;
    int u=(int)floorf(fx), v=(int)floorf(fy);
    fx-=u; fy-=v;
    return (1-fy)*((1-fx)*hashValue(u,v)+fx*hashValue(u+1,v))+
           fy*((1-fx)*hashValue(u,v+1)+fx*hashValue(u+1,v+1));
}

static CVPixelBufferRef pattern(OSType format, int xshift, int yshift) {
    CVPixelBufferRef p = NULL;
    NSDictionary *a = @{(__bridge NSString *)kCVPixelBufferIOSurfacePropertiesKey:@{},
        (__bridge NSString *)kCVPixelBufferMetalCompatibilityKey:@YES};
    if (CVPixelBufferCreate(kCFAllocatorDefault, W, H, format, (__bridge CFDictionaryRef)a, &p)) return NULL;
    if (CVPixelBufferLockBaseAddress(p,0)) { CFRelease(p); return NULL; }
    const BOOL planar = CVPixelBufferIsPlanar(p);
    unsigned char *l = planar ? CVPixelBufferGetBaseAddressOfPlane(p,0) : CVPixelBufferGetBaseAddress(p);
    size_t stride = planar ? CVPixelBufferGetBytesPerRowOfPlane(p,0) : CVPixelBufferGetBytesPerRow(p);
    for (int y=0;y<H;y++) for(int x=0;x<W;x++){
        const float v=116+29*sinf((float)(x-xshift)*.171f)+29*sinf((float)(y-yshift)*.099f)
                         +27*sinf((float)(x-xshift+y-yshift)*.293f)+28*cosf((float)(x-xshift)*.127f-(float)(y-yshift)*.271f);
        uint8_t c=(uint8_t)(uniqueScene ? 20+215*(.43f*lattice(x-xshift,y-yshift,48)+
                       .34f*lattice(x-xshift,y-yshift,13)+.23f*lattice(x-xshift,y-yshift,5)) : v);
        if(planar || format == kCVPixelFormatType_OneComponent8) l[(size_t)y*stride+(size_t)x]=c;
        else {
            unsigned char *q=l+(size_t)y*stride+(size_t)x*4;
            q[0]=q[1]=q[2]=c; q[3]=255;
        }
    }
    if (planar) {
        unsigned char *uv=CVPixelBufferGetBaseAddressOfPlane(p,1);
        size_t n=CVPixelBufferGetBytesPerRowOfPlane(p,1)*CVPixelBufferGetHeightOfPlane(p,1);
        memset(uv,128,n);
    }
    CVPixelBufferUnlockBaseAddress(p,0);
    return p;
}
static void report(NSString *name, CVPixelBufferRef motion, CVMetalTextureCacheRef cache,
                   CFAbsoluteTime start, OSStatus status) {
    if (!motion) {
        printf("%s no_output status=%d\n",name.UTF8String,(int)status);
        return;
    }
    CVMetalTextureRef m = cache ? fxfg_copy_apple_motion_texture(cache,motion) : NULL;
    printf("%s status=%d latency_ms=%.3f format=0x%08x extent=%zux%zu planes=%zu MetalView=%s\n",
           name.UTF8String,(int)status,(CFAbsoluteTimeGetCurrent()-start)*1000,
           (unsigned)CVPixelBufferGetPixelFormatType(motion), CVPixelBufferGetWidth(motion),
           CVPixelBufferGetHeight(motion), CVPixelBufferGetPlaneCount(motion),m?"yes":"no");
    // Read only a raw representative vector in this standalone diagnostic.
    const OSType f=CVPixelBufferGetPixelFormatType(motion);
    if (!CVPixelBufferIsPlanar(motion) &&
        (f==kCVPixelFormatType_TwoComponent16Half || f==kCVPixelFormatType_TwoComponent32Float) &&
        !CVPixelBufferLockBaseAddress(motion,kCVPixelBufferLock_ReadOnly)) {
        const size_t x=CVPixelBufferGetWidth(motion)/2,y=CVPixelBufferGetHeight(motion)/2;
        const unsigned char *row=(const unsigned char *)CVPixelBufferGetBaseAddress(motion)+
            y*CVPixelBufferGetBytesPerRow(motion);
        if(f==kCVPixelFormatType_TwoComponent32Float) {
            const float *v=(const float *)row+2*x; printf("raw_center=(%.4f,%.4f)\n",v[0],v[1]);
        } else {
            const uint16_t *v=(const uint16_t *)row+2*x; printf("raw_center_fp16=(0x%04x,0x%04x)\n",(unsigned)v[0],(unsigned)v[1]);
        }
        CVPixelBufferUnlockBaseAddress(motion,kCVPixelBufferLock_ReadOnly);
    }
    if (m) CFRelease(m);
}
static float fp16(uint16_t raw) {
    unsigned e=(raw>>10)&31u, m=raw&1023u;
    if(e==31) return NAN;
    float val=e ? ldexpf(1+(float)m/1024,(int)e-15) : ldexpf((float)m,-24);
    return raw&0x8000u ? -val : val;
}

static int difference(const void *x,const void *y) {
    float a=*(const float *)x,b=*(const float *)y;
    return (a>b)-(a<b);
}

static BOOL reportField(CVPixelBufferRef motion,CVMetalTextureCacheRef cache,int dx,int dy,
                        const char *scene,double ms) {
    if (!motion || CVPixelBufferIsPlanar(motion)) return NO;
    const OSType f=CVPixelBufferGetPixelFormatType(motion);
    const size_t w=CVPixelBufferGetWidth(motion), h=CVPixelBufferGetHeight(motion);
    CVMetalTextureRef mapped=cache ? fxfg_copy_apple_motion_texture(cache,motion) : NULL;
    if (!mapped) return NO;
    CFRelease(mapped);
    if (w < 20 || h < 20 || w > 1920 || h > 1080 ||
        (f!=kCVPixelFormatType_TwoComponent16Half && f!=kCVPixelFormatType_TwoComponent32Float) ||
        CVPixelBufferLockBaseAddress(motion,kCVPixelBufferLock_ReadOnly)) return NO;
    float *errors=calloc(w*h,sizeof(float));
    if (!errors) { CVPixelBufferUnlockBaseAddress(motion,kCVPixelBufferLock_ReadOnly); return NO; }
    const unsigned char *base=CVPixelBufferGetBaseAddress(motion);
    const size_t row=CVPixelBufferGetBytesPerRow(motion);
    const size_t bx=w/10, by=h/10; // remove known synthetic disocclusion border only
    double sum=0, mx=0, my=0;
    size_t n=0, bad=0;
    for(size_t y=by;y<h-by;y++) for(size_t x=bx;x<w-bx;x++) {
        float vx,vy;
        if(f==kCVPixelFormatType_TwoComponent16Half) {
            const uint16_t *p=(const uint16_t *)(base+y*row)+2*x;
            vx=fp16(p[0]);vy=fp16(p[1]);
        } else {
            const float *p=(const float *)(base+y*row)+2*x;
            vx=p[0];vy=p[1];
        }
        if (!isfinite(vx)||!isfinite(vy)) { bad++;continue; }
        float e=hypotf(vx+(float)dx,vy+(float)dy);
        mx+=vx; my+=vy; sum+=e; errors[n++]=e;
    }
    CVPixelBufferUnlockBaseAddress(motion,kCVPixelBufferLock_ReadOnly);
    qsort(errors,n,sizeof(*errors),difference);
    double mean=n?sum/n:INFINITY;
    double p95=n?errors[(n-1)*95/100]:INFINITY;
    printf("VT1080 scene=%s shift=(%d,%d) grid=%zux%zu format=%08x elapsed_ms=%.3f n=%zu bad=%zu mean_vector=(%.3f,%.3f) mean_epe_px=%.3f p95_epe_px=%.3f\n",
        scene,dx,dy,w,h,(unsigned)f,ms,n,bad,n?mx/n:0,n?my/n:0,mean,p95);
    free(errors);
    return n && !bad && mean<3.0 && p95<6.0;
}

static double monotonicMs(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC,&now)) return NAN;
    return (double)now.tv_sec*1000.+(double)now.tv_nsec/1.e6;
}

static int vtField(void) {
    W=1920;H=1080;
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    CVMetalTextureCacheRef cache=NULL;
    if(!device || CVMetalTextureCacheCreate(kCFAllocatorDefault,NULL,device,NULL,&cache)) return 2;
    OSStatus status=0;
    __attribute__((objc_precise_lifetime)) FXFGVTFlow *vt=[[FXFGVTFlow alloc] initWithWidth:W height:H status:&status];
    if (!vt) { CFRelease(cache); return 2; }
    const int shifts[][2]={{0,0},{24,-8},{-24,8},{64,-16}};
    BOOL all=YES;
    for(unsigned scene=0;scene<2;scene++) {
        uniqueScene=scene!=0;
        const char *sceneName=uniqueScene?"nonrepeating":"periodic";
        CVPixelBufferRef prev=pattern(kCVPixelFormatType_OneComponent8,0,0);
        if(!prev) { CFRelease(cache); return 2; }
        for(unsigned n=0;n<sizeof(shifts)/sizeof(shifts[0]);n++) {
            const int dx=shifts[n][0],dy=shifts[n][1];
            CVPixelBufferRef curr=pattern(kCVPixelFormatType_OneComponent8,dx,dy);
            if(!curr) { CFRelease(prev);CFRelease(cache);return 2; }
            __block BOOL accepted=NO;
            dispatch_semaphore_t ready=dispatch_semaphore_create(0);
            const double start=monotonicMs();
            status=[vt submitPrevious:prev current:curr completion:^(OSStatus code,CVPixelBufferRef motion) {
                if (!code) accepted=reportField(motion,cache,dx,dy,sceneName,monotonicMs()-start);
                else fprintf(stderr,"VT1080 callback status=%d\n",(int)code);
                dispatch_semaphore_signal(ready);
            }];
            CFRelease(curr);
            if(status) fprintf(stderr,"VT1080 submit status=%d\n",(int)status);
            else if(dispatch_semaphore_wait(ready,dispatch_time(DISPATCH_TIME_NOW,10*NSEC_PER_SEC))) {
                fputs("VT1080 callback timed out\n",stderr);
                // Returning exits this standalone diagnostic; don't free the
                // cache on this path because an async callback may still arrive.
                CFRelease(prev);
                return 2;
            }
            if(!accepted) all=NO;
        }
        CFRelease(prev);
    }
    CFRelease(cache);
    return all ? 0 : 1;
}

int main(int argc,char **argv) {
    @autoreleasepool {
        if (argc==2 && !strcmp(argv[1],"--vt-1080-field")) return vtField();
        if (argc!=1) return 2;
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        CVMetalTextureCacheRef cache=NULL;
        if(device) CVMetalTextureCacheCreate(kCFAllocatorDefault,NULL,device,NULL,&cache);
        OSStatus status=0;
        __attribute__((objc_precise_lifetime)) FXFGVTFlow *vt=[[FXFGVTFlow alloc] initWithWidth:W height:H status:&status];
        if(vt) {
            fprintf(stderr,"VideoToolbox source attributes: %s\n",vt.sourceAttributes.description.UTF8String ?: "(none)");
            const OSType formats[]={kCVPixelFormatType_OneComponent8,kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange,kCVPixelFormatType_32BGRA};
            for(unsigned i=0;i<sizeof(formats)/sizeof(formats[0]);++i){
                CVPixelBufferRef prev=pattern(formats[i],0,0), curr=pattern(formats[i],24,-8);
                if(prev && curr) {
                    dispatch_semaphore_t done=dispatch_semaphore_create(0);
                    const CFAbsoluteTime start=CFAbsoluteTimeGetCurrent();
                    status=[vt submitPrevious:prev current:curr completion:^(OSStatus s,CVPixelBufferRef motion){
                        report(@"VideoToolbox",motion,cache,start,s);
                        dispatch_semaphore_signal(done);
                    }];
                    if(status) report(@"VideoToolbox",NULL,cache,start,status);
                    else if(dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10*NSEC_PER_SEC))) {
                        fputs("VideoToolbox callback timed out\n",stderr);
                        return 2; // do not free the cache while a callback may still use it
                    }
                }
                if(prev) CFRelease(prev);
                if(curr) CFRelease(curr);
            }
        } else printf("VideoToolbox session unavailable status=%d\n",(int)status);
        CVPixelBufferRef prev=pattern(kCVPixelFormatType_32BGRA,0,0), curr=pattern(kCVPixelFormatType_32BGRA,24,-8);
        if(!prev || !curr) return 1;
        NSError *error=nil;
        const CFAbsoluteTime start=CFAbsoluteTimeGetCurrent();
        CVPixelBufferRef vision=fxfg_vision_copy_motion(prev,curr,&error);
        if(error) fprintf(stderr,"%s\n",error.localizedDescription.UTF8String);
        report(@"Vision",vision,cache,start,vision?0:-1);
        if(vision) CFRelease(vision);
        CFRelease(prev); CFRelease(curr);
        if(cache) CFRelease(cache);
    }
    return 0;
}
