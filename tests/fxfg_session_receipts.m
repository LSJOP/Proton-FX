#import "../fxfg/FXFGSessionReceipts.h"

int main(void) {
    @autoreleasepool {
        setenv("PROTON_FX_FXFG_BOUND_SESSION", "1", 1);
        CAMetalLayer *layer = (CAMetalLayer *)[NSObject new]; // association only, no GPU access
        fxfg_session_attach(7, 89, layer, nil);
        FXFGSessionFrame first = fxfg_session_frame(layer);
        NSCAssert(first.layer > 0 && first.frame == 1, @"expected tracked layer");
        fxfg_session_receipt(first, "render", 100);
        fxfg_session_receipt(first, "real", 101);
        fxfg_session_receipt(first, "generated", 0);
        NSDictionary *result = fxfg_session_drain();
        NSCAssert([result[@"frames"] count] == 2, @"accept only positive feedback");
        NSCAssert([result[@"layers"] count] == 1, @"attach witness");
        NSDictionary *native = result[@"layers"][0];
        NSCAssert([native[@"visible"] isEqual:@NO] && [native[@"foreground"] isEqual:@NO]
                  && [native[@"observed_at"] doubleValue] == 0, @"unobserved layer is not native focus proof");
        fxfg_session_detach(89);
        fxfg_session_receipt(first, "real", 102);
        NSCAssert(!fxfg_session_frame(layer).layer, @"untrack view/layer");
        result = fxfg_session_drain();
        NSCAssert([result[@"frames"] count] == 0 && [result[@"layers"] count] == 0, @"drop late retired receipt");
        fxfg_session_attach(7, 89, layer, nil);
        FXFGSessionFrame fresh = fxfg_session_frame(layer);
        NSCAssert(fresh.layer != first.layer && fresh.frame == 1, @"new layer generation");
        for (unsigned i = 0; i < 2049; ++i) fxfg_session_receipt(fresh, "render", 103);
        result = fxfg_session_drain();
        NSCAssert([result[@"frames"] count] == 2048 && [result[@"loss"] intValue] == 1, @"bounded queue overflow witness");
    }
    return 0;
}
