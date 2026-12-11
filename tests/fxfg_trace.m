#import <Foundation/Foundation.h>
#import "FXFGTrace.h"
#include <assert.h>
#include <unistd.h>
@interface TraceBuffer : NSObject
@property(nonatomic,strong) id commandQueue;
@end
@implementation TraceBuffer
@end
int main(int argc,const char **argv) {
    @autoreleasepool {
        assert(argc==2);
        setenv("PROTON_FX_FXFG_TRACE",argv[1],1);
        TraceBuffer *source=[TraceBuffer new],*child=[TraceBuffer new];
        source.commandQueue=[NSObject new];child.commandQueue=[NSObject new];
        fxfg_trace_bind((id)source,7,64);
        fxfg_trace_inherit((id)source,(id)child);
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
