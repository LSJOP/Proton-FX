#ifndef FXFG_DEV_GUEST_WIRE_H
#define FXFG_DEV_GUEST_WIRE_H

/* Unix side only: accepted caller supplies an already connected private
 * datagram descriptor. No opens, retries, reads, allocations, or fake peers.
 * Caller must poison the current lifetime epoch on a refused enqueue.
 * This does not change any WineMetal call IID, parameter or dispatch ABI. */
#include "FXFGDevDXMTProbe.h"
#include <errno.h>
#include <sys/socket.h>

static inline bool
fxfg_dev_guest_send(int fd, const struct fxfg_dxmt_provenance *proof, unsigned sequence, unsigned call)
{
    if (!proof || fd < 0 || !sequence || sequence > 64 || (call != 72 && call != 73)
        || !proof->xid || !proof->hwnd || proof->hwnd > UINT32_MAX || !proof->view || !proof->layer)
        return false;
    uint8_t packet[40] = {'F','X','F','G','G','W',1,0,(uint8_t)sequence,(uint8_t)call};
    for (size_t j = 0; j < 4; ++j) packet[12 + j] = (uint8_t)(proof->xid >> (24 - 8 * j));
    const uint64_t words[] = {proof->hwnd, proof->view, proof->layer};
    for (size_t i = 0; i < 3; ++i)
        for (size_t j = 0; j < 8; ++j) packet[16 + i * 8 + j] = (uint8_t)(words[i] >> (56 - 8 * j));
    const int caller_error = errno;
    const bool sent = send(fd, packet, sizeof packet, MSG_DONTWAIT | MSG_NOSIGNAL) == sizeof packet;
    errno = caller_error;
    return sent;
}

#endif
