#import <Foundation/Foundation.h>
#import <QuartzCore/CAMetalLayer.h>
#include <stdint.h>
@class NSView;

typedef struct { uint64_t layer, frame; } FXFGSessionFrame;
void fxfg_session_attach(uint64_t hwnd, uint64_t view, CAMetalLayer *layer, NSView *nativeView);
void fxfg_session_detach(uint64_t view);
// Admit only from the authenticated owner adapter after full OFF proof.
BOOL fxfg_session_admit(uint64_t layer, uint64_t receiptSequence);
BOOL fxfg_session_admitted(void);
BOOL fxfg_session_authorized(CAMetalLayer *layer);
BOOL fxfg_session_fail_admission(uint64_t expected);
uint64_t fxfg_session_admission_sequence(CAMetalLayer *layer);
FXFGSessionFrame fxfg_session_frame(CAMetalLayer *layer);
void fxfg_session_receipt(FXFGSessionFrame frame, const char *kind, double time);
// Unqualified WMTR observations; never trust them as a game identity.
NSDictionary *fxfg_session_drain(void);
BOOL fxfg_session_admit_tagged(uint64_t layer, uint64_t proof, NSString *tag);
