#import <Metal/Metal.h>
#include <stdint.h>
// Disabled unless an absolute private dump path is supplied in the worker env.
void fxfg_trace_bind(id<MTLCommandBuffer> buffer,uint64_t generation,uint64_t frame);
void fxfg_trace_inherit(id<MTLCommandBuffer> parent,id<MTLCommandBuffer> child);
void fxfg_trace_event(id<MTLCommandBuffer> buffer,const char *stage,double a,double b);
void fxfg_trace_dump(const char *reason);

// One diagnostic stream identity and frame sequence per CAMetalLayer, across on/off.
void fxfg_trace_source(id<MTLCommandBuffer> buffer,id layer,const char *stage);
id fxfg_trace_handle(id<MTLCommandBuffer> buffer);
