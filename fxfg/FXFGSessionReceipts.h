#import <Foundation/Foundation.h>
#import <QuartzCore/CAMetalLayer.h>
#include <stdint.h>
@class NSView;

typedef struct { uint64_t layer, frame; } FXFGSessionFrame;
void fxfg_session_attach(uint64_t hwnd, uint64_t view, CAMetalLayer *layer, NSView *nativeView);
void fxfg_session_detach(uint64_t view);
FXFGSessionFrame fxfg_session_frame(CAMetalLayer *layer);
void fxfg_session_receipt(FXFGSessionFrame frame, const char *kind, double time);
// Unqualified WMTR observations; never trust them as a game identity.
NSDictionary *fxfg_session_drain(void);
