#import "../fxfg/FXFGSessionReceipts.h"
#import "../fxfg/FXFGLayerGate.h"
#import "../fxfg/FXFGDevLayerTag.h"

static const char *fixtureKey = "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f";

static void test_dev_lifecycle(void) {
    uint8_t key[FXFG_DEV_TAG_BYTES], tag[FXFG_DEV_TAG_BYTES];
    FXFGDevLayerTags bounded = {0};
    NSCAssert(fxfg_dev_layer_key(fixtureKey, key), @"fixture uses a valid key");
    NSCAssert(!fxfg_dev_layer_key("short", key), @"refuse truncated key");
    const uint8_t expected[FXFG_DEV_TAG_BYTES] = {0x6f, 0x98, 0xd4, 0xe9, 0x19, 0x2a, 0x85, 0x95, 0xa9, 0x5c, 0x43, 0x9b, 0xfb, 0x1b, 0xc2, 0x64, 0xf1, 0x10, 0x0a, 0x7f, 0xd6, 0xaa, 0x64, 0xbd, 0xc7, 0x66, 0x8a, 0x38, 0x21, 0x7d, 0x21, 0x4f};
    NSCAssert(fxfg_dev_layer_tag(&bounded, key, 7, 89, 101, tag) &&
              memcmp(tag, expected, sizeof expected) == 0, @"Guest/Host common codec vector");
    for (unsigned i = 0; i < FXFG_DEV_TAG_MAX - 1; ++i)
        NSCAssert(fxfg_dev_layer_tag(&bounded, key, 7, 89, 1000 + i, tag), @"until fixed cap");
    NSCAssert(!fxfg_dev_layer_tag(&bounded, key, 7, 89, 2000, tag) && bounded.invalid,
              @"overflow invalidates entire epoch");

    setenv("PROTON_FX_FXFG_BOUND_SESSION", "1", 1);
    setenv("PROTON_FX_FXFG_DEV_LAYER_KEY", fixtureKey, 1);
    CAMetalLayer *first = (CAMetalLayer *)[NSObject new];
    CAMetalLayer *second = (CAMetalLayer *)[NSObject new];
    fxfg_session_attach(7, 89, first, nil);
    NSDictionary *created = fxfg_session_drain();
    NSCAssert([created[@"dev_attach_tags_valid"] isEqual:@YES] &&
              [created[@"layers"][0][@"dev_attach_tag"] length] == 64, @"created a private tag");
    NSCAssert(!fxfg_session_admit([created[@"layers"][0][@"layer"] unsignedLongLongValue],
                                  [created[@"sequence"] unsignedLongLongValue]), @"tag is not authorization");
    fxfg_session_detach(89);
    NSCAssert([fxfg_session_drain()[@"layers"] count] == 0, @"retired by the actual detach entry");
    fxfg_session_attach(7, 90, second, nil);
    NSDictionary *replacement = fxfg_session_drain();
    NSCAssert([replacement[@"dev_attach_tags_valid"] isEqual:@YES] &&
              ![replacement[@"layers"][0][@"dev_attach_tag"] isEqual:created[@"layers"][0][@"dev_attach_tag"]],
              @"new allocation gives a different tag");
    fxfg_session_attach(8, 91, first, nil);
    NSDictionary *reused = fxfg_session_drain();
    NSCAssert([reused[@"dev_attach_tags_valid"] isEqual:@NO], @"reuse invalidates whole DEV epoch");
    for (NSDictionary *row in reused[@"layers"])
        NSCAssert(!row[@"dev_attach_tag"], @"must not expose surviving proofs after reuse");
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        FXFGOffProof p = {.layer=1};
        for (unsigned i = 0; i < 40; ++i)
            NSCAssert(fxfg_off_sample(&p, 1+i*.25, 1.25+i*.25, 15, 15, true) == (i == 39),
                      @"Require ten seconds of continuous real OFF samples");
        NSCAssert(fxfg_off_feedback_gap(&p, 11, 11.25, 15, 1, true), @"Capture OFF feedback collapse");
        NSCAssert(!fxfg_off_feedback_gap(&p, 11, 11.25, 15, 5, true), @"At floor");
        NSCAssert(!fxfg_off_feedback_gap(&p, 11, 11.25, 4, 0, true), @"Source also stalled");
        NSCAssert(!fxfg_off_feedback_gap(&p, 11, 11.25, 15, 0, false), @"Invalid proof");
        NSCAssert(!fxfg_off_feedback_gap(&p, 12, 12.25, 15, 0, true), @"Discontinuous");
        NSCAssert(!fxfg_off_sample(&p, 11, 11.25, 15, 0, true) && !p.layer, @"Submission alone is insufficient");
        p.layer = 1;
        NSCAssert(!fxfg_off_sample(&p, 1, 1.25, 4, 15, true) && !p.layer, @"Render floor");
        p.layer = 2;
        NSCAssert(!fxfg_off_sample(&p, 1, 4, 180, 180, true) && !p.layer, @"Missing interval");
        p.layer = 3;
        NSCAssert(!fxfg_off_sample(&p, 1, 1.25, 15, 15, false) && !p.layer, @"Owner lost");
        if (argc == 2 && !strcmp(argv[1], "--session")) {
            setenv("PROTON_FX_FXFG_BOUND_SESSION", "1", 1);
            setenv("PROTON_FX_FXFG_SESSION_KEY", fixtureKey, 1);
            CAMetalLayer *candidate = (CAMetalLayer *)[NSObject new];
            fxfg_session_attach(7, 89, candidate, nil);
            NSDictionary *batch = fxfg_session_drain();
            NSDictionary *row = batch[@"layers"][0];
            NSString *tag = row[@"session_attach_tag"];
            NSCAssert(tag.length == 64 && !row[@"dev_attach_tag"] && !batch[@"dev_attach_tags_valid"], @"Scoped production receipt");
            NSCAssert(!fxfg_session_admit(1, 2) && !fxfg_session_admit_tagged(1, 2, tag), @"A tag cannot replace native focus");
            fxfg_session_detach(89);
            fxfg_session_attach(7, 89, candidate, nil);
            NSCAssert(!fxfg_session_drain()[@"layers"][0][@"session_attach_tag"], @"Reused address invalidates epoch");
            return 0;
        }
        if (argc == 2 && !strcmp(argv[1], "--dev-lifecycle")) {
            test_dev_lifecycle();
            return 0;
        }
        unsetenv("PROTON_FX_FXFG_DEV_LAYER_KEY");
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
        NSCAssert(!fxfg_layer_gate_fail(&gate, 8, 11), @"A late failure cannot retire a replacement");
        NSCAssert(fxfg_layer_gate_keep(&gate, true, 11), @"Replacement still admitted");
        NSCAssert(fxfg_layer_gate_fail(&gate, 10, 11), @"Terminal renderer fault retires current proof");
        NSCAssert(!fxfg_layer_gate_admit(&gate, 11, 10, 12, true), @"No retry with failed proof");
        NSCAssert(fxfg_layer_gate_admit(&gate, 11, 12, 12, true), @"New proof may explicitly rearm");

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
        NSCAssert(!result[@"dev_attach_tags_valid"] && !result[@"layers"][0][@"dev_attach_tag"],
                  @"stock receipt shape is unchanged without explicit DEV key");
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
