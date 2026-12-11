#include "FXFGDevGuestWire.h"
#include <assert.h>
#include <stdio.h>
#include <unistd.h>

int main(void) {
    int fd[2];
    assert(socketpair(AF_UNIX, SOCK_DGRAM, 0, fd) == 0);
    const struct fxfg_dxmt_provenance proof = {31, 7, 89, 101};
    assert(fxfg_dev_guest_send(fd[0], &proof, 1, 72));
    uint8_t status[40];
    assert(recv(fd[1], status, sizeof status, 0) == sizeof status);
    assert(status[7] == 0 && status[8] == 1 && status[9] == 72 && status[15] == 31
           && status[23] == 7 && status[31] == 89 && status[39] == 101);
    assert(!fxfg_dev_guest_send(fd[0], &proof, 1, 74));
    // No receiver drains this socket. A bounded send must fail, not wait.
    unsigned accepted = 0;
    errno = EDOM;
    while (accepted < 4096 && fxfg_dev_guest_send(fd[0], &proof, 2, 73)) ++accepted;
    assert(accepted < 4096 && errno == EDOM);
    close(fd[0]);
    close(fd[1]);
    puts("private-wire-layout=verified; saturated-enqueue=returned-without-wait");
    return 0;
}
