#import <Foundation/Foundation.h>
#import "FXFGTrace.h"
#import "FXFGTraceStall.h"
#include <assert.h>
#include <unistd.h>
@interface TraceBuffer : NSObject
@property(nonatomic,strong) id commandQueue;
@end
@implementation TraceBuffer
@end
static void testSustainedTraceTrigger(void) {
    FXFGTraceStall stall = {0};
    for (int i=0; i<5; ++i) assert(!fxfg_trace_stall_step(&stall,1,60,58));
    assert(!fxfg_trace_stall_step(&stall,1,60,0));
    assert(!fxfg_trace_stall_step(&stall,1,60,21)); // partial recovery breaks collapse streak
    assert(!fxfg_trace_stall_step(&stall,1,60,0));
    assert(!fxfg_trace_stall_step(&stall,1,60,0));
    assert(!strcmp(fxfg_trace_stall_step(&stall,1,60,0),"sustained_real_feedback_stall_with_source"));
    for (int i=0; i<3; ++i) assert(!fxfg_trace_stall_step(&stall,1,0,0)); // only once per epoch
    stall = (FXFGTraceStall){0}; // toggling retires all votes and arm state
    for (int i=0; i<3; ++i) assert(!fxfg_trace_stall_step(&stall,1,0,0));
    for (int i=0; i<5; ++i) assert(!fxfg_trace_stall_step(&stall,1,60,60));
    assert(!fxfg_trace_stall_step(&stall,1,0,60));
    assert(!fxfg_trace_stall_step(&stall,1,0,20));
    assert(!strcmp(fxfg_trace_stall_step(&stall,1,0,0),"sustained_source_submission_stall"));
}

int main(int argc,const char **argv) {
    @autoreleasepool {
        assert(argc==2 || argc==3);
        testSustainedTraceTrigger();
        setenv("PROTON_FX_FXFG_TRACE",argv[1],1);
        if(argc==3) setenv("PROTON_FX_FXFG_TRACE_ON_ONLY","1",1);
        TraceBuffer *source=[TraceBuffer new],*child=[TraceBuffer new];
        source.commandQueue=[NSObject new];child.commandQueue=[NSObject new];
        fxfg_trace_bind((id)source,7,64);
        fxfg_trace_inherit((id)source,(id)child);
        if(argc==3) {
            // Cross-layer, stock and valid callbacks must not take the one dump.
            fxfg_trace_event((id)child,"stock_feedback",0,0);
            fxfg_trace_event((id)child,"generated_feedback",3,0);
            fxfg_trace_bind((id)child,8,64);
            fxfg_trace_event((id)child,"real_feedback",3,0);
            fxfg_trace_event((id)child,"generated_feedback",2,0);
            fxfg_trace_bind((id)child,8,65);
            fxfg_trace_event((id)child,"real_feedback",4,0);
            fxfg_trace_event((id)child,"generated_feedback",4,0);
            NSString *text=nil;
            for(unsigned i=0;i<300;++i) {
                text=[NSString stringWithContentsOfFile:@(argv[1]) encoding:NSUTF8StringEncoding error:NULL];
                if([text containsString:@"midpoint_tied_endpoint"] && [text containsString:@"\"serial\":6,"]) break;
                usleep(10000);
            }
            assert([text containsString:@"midpoint_tied_endpoint"] && [text containsString:@"\"serial\":6,"]);
            puts("ON trace: reversed callbacks and layer isolation passed");
            return 0;
        }
        for(unsigned i=0;i<40000;++i) fxfg_trace_event((id)child,"test",i,0);
        fxfg_trace_dump("test_overflow"); fxfg_trace_dump("duplicate");
        NSString *path=@(argv[1]); NSString *text=nil;
        for(unsigned i=0;i<300;++i) {
            text=[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:NULL];
            if([text hasSuffix:@"\"b\":0.000000000}\n"] && [text containsString:@"\"serial\":40000,"]) break;
            usleep(10000);
        }
        NSArray *lines=[text componentsSeparatedByString:@"\n"];
        assert(lines.count==32770);
        NSDictionary *header=[NSJSONSerialization JSONObjectWithData:[lines[0] dataUsingEncoding:NSUTF8StringEncoding] options:0 error:NULL];
        assert([header[@"reason"] isEqual:@"test_overflow"]);
        for(unsigned i=1;i<=32768;++i) {
            NSDictionary *entry=[NSJSONSerialization JSONObjectWithData:[lines[i] dataUsingEncoding:NSUTF8StringEncoding] options:0 error:NULL];
            assert([entry[@"serial"] unsignedIntValue]==i+7232);
            assert([entry[@"queue"] unsignedIntValue]==2);
            assert([entry[@"generation"] unsignedIntValue]==7 && [entry[@"frame"] unsignedIntValue]==64);
        }
        puts("bounded trace rollover, frame/queue inheritance and single dump passed");
    }
}
