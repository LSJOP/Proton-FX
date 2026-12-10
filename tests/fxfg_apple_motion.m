#import "../fxfg/FXFGAppleMotion.h"
#import <dispatch/dispatch.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

enum { W=1472, H=960 };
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
        uint8_t c=(uint8_t)v;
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
int main(void) {
    @autoreleasepool {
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
