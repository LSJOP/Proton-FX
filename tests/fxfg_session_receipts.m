#import "../fxfg/FXFGSessionReceipts.h"
#import "../fxfg/FXFGLayerGate.h"

int main(void) {
    @autoreleasepool {
        FXFGLayerGate gate = {0};
        NSCAssert(!fxfg_layer_gate_admit(&gate, 10, 8, 8, false), @"No proof without live target");
        NSCAssert(!fxfg_layer_gate_admit(&gate, 10, 8, 13, true), @"Overdue batch cannot admit");
        NSCAssert(!fxfg_layer_gate_admit(&gate, 10, 14, 13, true), @"Future batch cannot admit");
        NSCAssert(!fxfg_layer_gate_live(10,11,true,true,10,10.2), @"Foreign or ambiguous layer");
        NSCAssert(!fxfg_layer_gate_live(10,10,true,true,10,10.8), @"Stale AppKit witness");
        NSCAssert(fxfg_layer_gate_admit(&gate, 10, 8, 8, true), @"Qualified exact layer");
        NSCAssert(fxfg_layer_gate_keep(&gate, true, 8), @"Resident admission needs no adapter heartbeat");
        NSCAssert(!fxfg_layer_gate_keep(&gate, false, 9), @"Loss revokes admission");
        NSCAssert(!fxfg_layer_gate_admit(&gate, 10, 8, 9, true), @"Refuse consumed proof replay");
        NSCAssert(!fxfg_layer_gate_admit(&gate, 11, 9, 10, true), @"Reject the formerly unconsumed pre-revocation proof");
        NSCAssert(fxfg_layer_gate_admit(&gate, 11, 10, 10, true), @"Fresh proof after replacement");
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
        NSCAssert(!fxfg_session_authorized(layer), @"unbound layer uses stock");
        NSCAssert(!fxfg_session_admit(first.layer, [result[@"sequence"] unsignedLongLongValue]),
                  @"receipt without initialized native view cannot authorize a layer");
        NSCAssert(!fxfg_session_authorized(layer), @"receipt itself is not authority");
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
