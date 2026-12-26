// Standalone diagnostic. The host never links this code.
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import "FXFGInterpolator.h"
#import "FXFGVTRegistration.h"
#include <assert.h>
typedef id<MTLTexture> Tex;
typedef id<MTLCommandBuffer> CB;
static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static id<MTLLibrary> library;
static int scene;
static Tex previous,current,reference;
static Tex make(MTLPixelFormat format) {
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:1920 height:1080 mipmapped:NO];
    d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite|MTLTextureUsageRenderTarget;
    d.storageMode=MTLStorageModePrivate;
    return [dev newTextureWithDescriptor:d];
}
static double finish(CB c) {
    [c commit]; [c waitUntilCompleted];
    if(c.status!=MTLCommandBufferStatusCompleted){NSLog(@"%@",c.error);abort();}
    return (c.GPUEndTime-c.GPUStartTime)*1000;
}
static id<MTLComputePipelineState> pipeline(NSString *name) {
    static NSMutableDictionary *cache;
    if(!cache)cache=[NSMutableDictionary new];
    if(!cache[name])cache[name]=[dev newComputePipelineStateWithFunction:[library newFunctionWithName:name] error:NULL];
    assert(cache[name]);return cache[name];
}
static void dispatch(CB c,NSString *name,NSArray *textures,id<MTLBuffer> counts,simd_float4 opt) {
    id<MTLComputeCommandEncoder> e=[c computeCommandEncoder];
    [e setComputePipelineState:pipeline(name)];
    NSUInteger i=0;for(Tex t in textures)[e setTexture:t atIndex:i++];
    if(counts) {
        [e setBuffer:counts offset:0 atIndex:0];
        if([name isEqual:@"errors"])[e setBytes:&scene length:4 atIndex:1];
    } else [e setBytes:&opt length:16 atIndex:0];
    [e dispatchThreadgroups:MTLSizeMake(240,135,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    [e endEncoding];
}
static void fill(Tex t,Tex v,Tex d,float time,BOOL layered) {
    CB c=[queue commandBuffer];
    dispatch(c,@"scene",@[t,v,d],nil,(simd_float4){scene,time,layered,0});finish(c);
}
static void stats(NSString *name,NSArray *inputs,double gpu,BOOL vectors) {
    id<MTLBuffer> buf=[dev newBufferWithLength:128 options:MTLResourceStorageModeShared];
    CB c=[queue commandBuffer];
    dispatch(c,vectors?@"checkMotion":@"errors",inputs,buf,(simd_float4){0});finish(c);
    uint32_t *v=buf.contents;
    printf("%d,%s,%.6f",scene,name.UTF8String,gpu);
    for(int i=0;i<(vectors?18:21);i++)printf(",%u",v[i]);
    puts("");
}
static NSData *snapshot(Tex t,NSString *name) {
    NSUInteger pitch=((t.width*(t.pixelFormat==MTLPixelFormatRG32Float?8:4)+255)/256)*256;
    id<MTLBuffer> buf=[dev newBufferWithLength:pitch*t.height options:MTLResourceStorageModeShared];
    CB c=[queue commandBuffer];id<MTLBlitCommandEncoder> b=[c blitCommandEncoder];
    [b copyFromTexture:t sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
        sourceSize:MTLSizeMake(t.width,t.height,1) toBuffer:buf destinationOffset:0
        destinationBytesPerRow:pitch destinationBytesPerImage:0];
    [b endEncoding];finish(c);
    NSData *data=[NSData dataWithBytes:buf.contents length:buf.length];
    if(name) assert(([data writeToFile:[NSString stringWithFormat:@"%d-%@-%lux%lu-f%lu-p%lu.raw",scene,name,t.width,t.height,t.pixelFormat,pitch] atomically:YES]));
    return data;
}
static Tex post(NSString *name,Tex g,Tex motion) {
    static NSMutableDictionary *cache;if(!cache)cache=[NSMutableDictionary new];
    if(!cache[name]) {
        MTLRenderPipelineDescriptor *d=[MTLRenderPipelineDescriptor new];
        d.vertexFunction=[library newFunctionWithName:@"fxfg_image_vs"];
        d.fragmentFunction=[library newFunctionWithName:[name isEqual:@"reprojectFixed"]?@"reproject":name];assert(d.fragmentFunction);
        d.colorAttachments[0].pixelFormat=current.pixelFormat;
        cache[name]=[dev newRenderPipelineStateWithDescriptor:d error:NULL];
    }
    Tex out=make(current.pixelFormat);
    MTLRenderPassDescriptor *p=[MTLRenderPassDescriptor renderPassDescriptor];
    p.colorAttachments[0].texture=out;p.colorAttachments[0].storeAction=MTLStoreActionStore;
    CB c=[queue commandBuffer];id<MTLRenderCommandEncoder> e=[c renderCommandEncoderWithDescriptor:p];
    [e setRenderPipelineState:cache[name]];
    int i=0;for(Tex t in @[previous,current,g,motion])[e setFragmentTexture:t atIndex:i++];
    [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];[e endEncoding];
    stats(name,@[reference,out,previous,current],finish(c),NO);
    return out;
}
static FXFGVTField *getField(FXFGVTBridge *bridge,Tex a,Tex b,unsigned idx) {
    CB c=[queue commandBuffer];
    dispatch_semaphore_t ready=dispatch_semaphore_create(0);
    __block FXFGVTField *field;
    FXFGTextureStamp stamp={{1,1,1,1},idx,1,1920,1080},next=stamp;next.frame++;next.allocation=2;
    BOOL ok=[bridge encodeOnProducer:c previous:a current:b previousStamp:stamp currentStamp:next
        deadline:CACurrentMediaTime()+4 completion:^(FXFGVTField *f){field=f;dispatch_semaphore_signal(ready);}];
    assert(ok);[c commit];assert(!dispatch_semaphore_wait(ready,dispatch_time(DISPATCH_TIME_NOW,5*NSEC_PER_SEC)));assert(field);
    return field;
}
static void registerField(FXFGVTField *f,Tex d,Tex m) {
    CB c=[queue commandBuffer];FXFGTextureStamp stamp=f.currentColor;stamp.allocation=3;
    FXFGVTGridCalibration cal={1920,1080,120,68,8,8,16,16,1,true};
    assert(fxfg_encode_registered_vt(c,pipeline(@"fxfg_register_vt_grid"),f,cal,(FXFGColorViewport){0,0,1920,1080},stamp,d,m));
    finish(c);
}
static void probe(int trial) {
    const MTLPixelFormat color=MTLPixelFormatBGRA8Unorm,vec=MTLPixelFormatRG16Float;
    Tex seed=make(color),truth=make(vec),grid=make(vec),flat=make(MTLPixelFormatR32Float),depth=make(MTLPixelFormatR32Float);
    previous=make(color);current=make(color);reference=make(color);
    fill(seed,truth,flat,-1,NO);fill(previous,truth,flat,0,NO);fill(reference,truth,flat,.5,NO);
    fill(current,truth,depth,1,YES);
    FXFGVTBridge *bridge=[[FXFGVTBridge alloc] initWithQueue:queue lumaPipeline:pipeline(@"fxfg_color_luma")
        colorSize:MTLSizeMake(1920,1080,1) calibratedGridSize:MTLSizeMake(120,68,1)];
    FXFGVTField *field=getField(bridge,previous,current,10);
    registerField(field,flat,grid);
    Tex refined=make(vec);
    CB rc=[queue commandBuffer];
    id<MTLComputeCommandEncoder> enc=[rc computeCommandEncoder];
    [enc setComputePipelineState:pipeline(@"fxfg_refine_motion")];
    [enc setTexture:previous atIndex:0];[enc setTexture:current atIndex:1];[enc setTexture:grid atIndex:2];[enc setTexture:refined atIndex:3];
    [enc dispatchThreadgroups:MTLSizeMake(120,68,1) threadsPerThreadgroup:MTLSizeMake(16,16,1)];
    [enc endEncoding];stats(@"fixedMotion",@[truth,field.grid,refined],finish(rc),YES);
    if(!trial)snapshot(refined,@"refined");
    stats(@"motion",@[truth,field.grid,grid],0,YES);
    stats(@"hold",@[reference,current,previous,current],0,NO);
    if(!trial) {
        snapshot(previous,@"A");snapshot(current,@"B");snapshot(reference,@"reference");
        snapshot(field.grid,@"vt");snapshot(grid,@"registered");snapshot(truth,@"exact");
    }
    Tex shaped=make(vec);registerField(field,depth,shaped);
    Tex seedMotion=make(vec),seedDepth=make(MTLPixelFormatR32Float);
    fill(previous,seedMotion,seedDepth,0,YES);
    for(NSString *mode in @[@"raw",@"exact",@"depth",@"both",@"depthRegistration",@"reverse",@"history",@"refine"]) @autoreleasepool {
        BOOL exact=[mode isEqual:@"exact"]||[mode isEqual:@"both"];
        BOOL z=[mode isEqual:@"depth"]||[mode isEqual:@"both"];
        Tex m=[mode isEqual:@"refine"]?refined:exact?truth:[mode isEqual:@"depthRegistration"]?shaped:grid;
        Tex d=z?depth:flat;
        FXFGInterpolator *fx=[[FXFGInterpolator alloc]initWithColor:current depth:d motion:m];assert(fx);
        float scale=[mode isEqual:@"reverse"]?-1:1;
        FXFGCamera cam={.nearPlane=.1,.farPlane=100,.verticalFOV=60,.aspectRatio=16.f/9,.motionVectorScale={scale,scale}};
        BOOL reset=[mode isEqual:@"history"];
        CB c;
        Tex prior=seed,next=make(color);
        int history=reset?1:8;
        fill(prior,seedMotion,seedDepth,-history,YES);
        for(int j=1-history;j<=0;j++) {
            fill(next,seedMotion,seedDepth,j,YES);
            c=[queue commandBuffer];
            [fx encodeOn:c previousColor:prior currentColor:next depth:z?seedDepth:flat motion:seedMotion
                  camera:cam deltaTime:1.f/60 resetHistory:j==1-history];
            finish(c);
            Tex tmp=prior;prior=next;next=tmp;
        }
        c=[queue commandBuffer];
        Tex g=[fx encodeOn:c previousColor:previous currentColor:current depth:d motion:m camera:cam deltaTime:1.f/60 resetHistory:NO];
        assert(g);stats(mode,@[reference,g,previous,current],finish(c),NO);
        if(!trial)snapshot(g,mode);
        if([mode isEqual:@"refine"]) {
            Tex out=post(@"reprojectFixed",g,m);
            if(!trial)snapshot(out,@"fixed");
        }
        if([mode isEqual:@"raw"]) {
            for(NSString *n in @[@"fxfg_image_protect_motion",@"consensus",@"boundary",@"reproject",@"fxfg_image_quality"]) @autoreleasepool {
                Tex out=post(n,g,m);
                if(!trial)snapshot(out,n);
                Tex copy=make(color);c=[queue commandBuffer];id<MTLBlitCommandEncoder> blit=[c blitCommandEncoder];
                [blit copyFromTexture:out toTexture:copy];[blit endEncoding];finish(c);
                assert([snapshot(copy,nil) isEqualToData:snapshot(out,nil)]);
            }
        }
    }
}
int main(int argc,char **argv) {
    @autoreleasepool {
        assert(argc==2);dev=MTLCreateSystemDefaultDevice();queue=[dev newCommandQueue];
        library=[dev newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:NULL];assert(library);
        for(int trial=0;trial<3;trial++)for(scene=0;scene<3;scene++) @autoreleasepool {probe(trial);}
    }
}
