#include "FXFGHistory.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    FXFGColorHistory h={0}, replacement={0};
    FXFGColorLoan first, second, rejected, third;
    assert(fxfg_history_borrow(&h,&first) && first.slot==0 && !first.hasPrevious);
    assert(!fxfg_history_borrow(&h,&rejected));
    assert(fxfg_history_finish(&h,first,true));
    assert(!fxfg_history_finish(&h,first,false));
    assert(fxfg_history_borrow(&h,&second) && second.hasPrevious && second.slot==1);
    assert(!fxfg_history_finish(&h,first,true));
    assert(!fxfg_history_borrow(&h,&rejected));
    assert(fxfg_history_finish(&h,second,true));
    assert(fxfg_history_borrow(&h,&third) && third.slot==0 && third.hasPrevious);
    assert(fxfg_history_finish(&h,third,false));
    assert(fxfg_history_borrow(&h,&third) && !third.hasPrevious && third.serial==4);
    assert(fxfg_history_borrow(&replacement,&first) && !first.hasPrevious);
    puts("PASS: double-buffer loan, no in-flight overwrite, duplicate completion, failure and new generation");
}
