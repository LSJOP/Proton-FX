#import "FXFGTrace.h"
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#include <os/lock.h>
#include <stdatomic.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

typedef struct { uint64_t generation,frame,queue; } Frame;
typedef struct { uint64_t serial; Frame key; double time,a,b; const char *stage; } Event;
static Event baseEvents[32768], *events=baseEvents;
static size_t capacity=32768;
static BOOL compareRun;
static uint64_t serial;
static os_unfair_lock traceLock=OS_UNFAIR_LOCK_INIT;
static atomic_uint_fast64_t queueSerial;
static const char frameKey,queueKey;
static BOOL watchFeedback;
static BOOL enabled(void) {
    static dispatch_once_t once; static BOOL active;
    dispatch_once(&once, ^{ const char *p=getenv("PROTON_FX_FXFG_TRACE"); active=p && p[0]=='/';
        const char *scope=getenv("PROTON_FX_FXFG_TRACE_ON_ONLY");
        watchFeedback=active && scope && !strcmp(scope,"1");
        const char *mode=getenv("PROTON_FX_BETA10");
        if (active && mode && (!strcmp(mode,"compare1121") || !strcmp(mode,"repair1121") || !strcmp(mode,"rebase1121") || !strcmp(mode,"split1121") || !strcmp(mode,"tail1121"))) {
            Event *large=calloc(131072,sizeof(Event));
            if (large) { events=large; capacity=131072; compareRun=YES; }
        }
    });
    return active;
}
void fxfg_trace_bind(id<MTLCommandBuffer> buffer,uint64_t generation,uint64_t frame) {
    if(!enabled() || !buffer) return;
    id queue=buffer.commandQueue;
    NSNumber *token=objc_getAssociatedObject(queue,&queueKey);
    if(!token) @synchronized(queue) {
        token=objc_getAssociatedObject(queue,&queueKey);
        if(!token) {
            token=@(atomic_fetch_add(&queueSerial,1)+1);
            objc_setAssociatedObject(queue,&queueKey,token,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
    }
    Frame value={generation,frame,token.unsignedLongLongValue};
    objc_setAssociatedObject(buffer,&frameKey,[NSData dataWithBytes:&value length:sizeof(value)],OBJC_ASSOCIATION_RETAIN_NONATOMIC);
}
static const char layerKey;
static atomic_uint_fast64_t layerSerial;
void fxfg_trace_source(id<MTLCommandBuffer> buffer,id layer,const char *stage) {
    if(!enabled() || !layer || !buffer) return;
    @synchronized(layer) {
        NSMutableDictionary *state=objc_getAssociatedObject(layer,&layerKey);
        if(!state) {
            state=[@{@"stream":@(atomic_fetch_add(&layerSerial,1)+1),@"frame":@0} mutableCopy];
            objc_setAssociatedObject(layer,&layerKey,state,OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        }
        uint64_t frame=[state[@"frame"] unsignedLongLongValue]+1;state[@"frame"]=@(frame);
        fxfg_trace_bind(buffer,[state[@"stream"] unsignedLongLongValue],frame);
    }
    fxfg_trace_event(buffer,stage,0,0);
}
id fxfg_trace_handle(id<MTLCommandBuffer> buffer) {
    if(!enabled()) return nil;
    id handle=[NSObject new];
    objc_setAssociatedObject(handle,&frameKey,objc_getAssociatedObject(buffer,&frameKey),OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    return handle;
}
void fxfg_trace_inherit(id<MTLCommandBuffer> parent,id<MTLCommandBuffer> child) {
    if(!enabled() || !child) return;
    NSData *value=objc_getAssociatedObject(parent,&frameKey);
    if(value.length==sizeof(Frame)) {
        Frame frame; [value getBytes:&frame length:sizeof(frame)];
        fxfg_trace_bind(child,frame.generation,frame.frame);
    }
}
// Only diagnostic ON runs compare callbacks. Keep a bounded join across
// reordered handlers. A missing callback cannot establish a dropped frame.
typedef struct { uint64_t generation,frame; double real,mid; } Feedback;
static Feedback feedback[64];
static const char *observeFeedback(Event e) {
    const BOOL real=!strcmp(e.stage,"real_feedback");
    if(!real && strcmp(e.stage,"generated_feedback")) return NULL;
    if(!isfinite(e.a) || e.a<=0) return "invalid_presented_time";
    Feedback *pair=&feedback[e.key.frame%64];
    if(pair->generation!=e.key.generation || pair->frame!=e.key.frame)
        *pair=(Feedback){.generation=e.key.generation,.frame=e.key.frame};
    if(real) pair->real=e.a; else pair->mid=e.a;
    if(pair->real && pair->mid>=pair->real)
        return pair->real==pair->mid ? "midpoint_tied_endpoint" : "midpoint_after_endpoint";
    return NULL;
}

void fxfg_trace_event(id<MTLCommandBuffer> buffer,const char *stage,double a,double b) {
    if(!enabled()) return;
    NSData *data=objc_getAssociatedObject(buffer,&frameKey);
    if(data.length!=sizeof(Frame)) return;
    Frame frame; [data getBytes:&frame length:sizeof(frame)];
    Event event={.key=frame,.time=CACurrentMediaTime(),.stage=stage,.a=a,.b=b};
    os_unfair_lock_lock(&traceLock);
    event.serial=++serial; events[(serial-1)%capacity]=event;
    const char *reason=watchFeedback && frame.frame>=64 ? observeFeedback(event) : NULL;
    os_unfair_lock_unlock(&traceLock);
    // Never copy the event ring on a drawable callback thread.
    if(reason) {
        static dispatch_once_t once;
        dispatch_once(&once,^{
            dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0), ^{
                fxfg_trace_dump(reason);
            });
        });
    }
}
void fxfg_trace_dump(const char *reason) {
    if(!enabled()) return;
    os_unfair_lock_lock(&traceLock);
    BOOL warmed=serial && events[(serial-1)%capacity].key.frame>=64;
    os_unfair_lock_unlock(&traceLock);
    if(!warmed) return;
    static atomic_bool dumped;
    BOOL segment=compareRun && !strcmp(reason,"control_disabled");
    if(!segment && atomic_exchange(&dumped,true)) return;
    Event *copy=malloc(capacity*sizeof(Event)); if(!copy) return;
    os_unfair_lock_lock(&traceLock);
    memcpy(copy,events,capacity*sizeof(Event)); uint64_t end=serial;
    os_unfair_lock_unlock(&traceLock);
    NSString *path=@(getenv("PROTON_FX_FXFG_TRACE"));
    NSString *fileName=segment ? [path stringByAppendingFormat:@".%llu",end] : path;
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0), ^{
        int fd=open(fileName.fileSystemRepresentation,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(fd>=0) {
            FILE *file=fdopen(fd,"w");
            if(file) {
                fprintf(file,"{\"reason\":\"%s\",\"last_serial\":%llu,\"clock\":\"CACurrentMediaTime\"}\n",reason,end);
                uint64_t start=end>capacity ? end-capacity : 0;
                for(uint64_t i=start;i<end;++i) {
                    Event e=copy[i%capacity];
                    fprintf(file,"{\"serial\":%llu,\"generation\":%llu,\"frame\":%llu,\"queue\":%llu,\"time\":%.9f,\"stage\":\"%s\",\"a\":%.9f,\"b\":%.9f}\n",e.serial,e.key.generation,e.key.frame,e.key.queue,e.time,e.stage,e.a,e.b);
                }
                fclose(file);
            } else close(fd);
        }
        free(copy);
    });
}
