/* Independently staged Unix side of the versioned DEV companion.
 * No changes to the FX Host, game, WineMetal or the WMTR wire/table. */
#define _GNU_SOURCE
#include "FXFGDevWinePair.h"
#include "FXFGDevGuestWire.h"
#include <fcntl.h>
#include <limits.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <unistd.h>

_Static_assert(sizeof(struct fxfg_wine_pair_request) == 56, "DEV paired record ABI");
enum { FXFG_PAIR_REFUSED = 0xc0000001u };

static atomic_flag busy = ATOMIC_FLAG_INIT;
static atomic_bool failed;
static int owned_fd = -1;
static unsigned sequence;

static int duplicate_owned_endpoint(void)
{
    const char *s = getenv("PROTON_FX_FXFG_DEV_GUEST_WIRE_FD");
    if (!s || *s < '1' || *s > '9') return -1;
    unsigned digits = 0, n = 0;
    while (*s >= '0' && *s <= '9') {
        const unsigned digit = (unsigned)(*s++ - '0');
        if (++digits > 10 || n > (INT_MAX - digit) / 10u) return -1;
        n = 10 * n + digit;
    }
    if (*s || n < 3 || !geteuid()) return -1;
    const int fd = fcntl((int)n, F_DUPFD_CLOEXEC, 3);
    if (fd < 0) return -1;
    struct sockaddr_storage peer;
    socklen_t len = sizeof peer;
    struct ucred credentials;
    socklen_t cred_len = sizeof credentials;
    int type;
    socklen_t type_len = sizeof type;
    if (getpeername(fd, (void *)&peer, &len) < 0 || peer.ss_family != AF_UNIX
        || getsockopt(fd, SOL_SOCKET, SO_TYPE, &type, &type_len) < 0 || type_len != sizeof type || type != SOCK_DGRAM
        || getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &credentials, &cred_len) < 0
        || cred_len != sizeof credentials || credentials.uid != geteuid() || credentials.pid <= 0) {
        close(fd);
        return -1;
    }
    return fd;
}

static uint32_t pair_entry(void *args)
{
    struct fxfg_wine_pair_request *r = args;
    if (!fxfg_wine_pair_request_valid(r) || atomic_load(&failed)) return FXFG_PAIR_REFUSED;
    if (atomic_flag_test_and_set(&busy)) {
        atomic_store(&failed, true); // no wait on the renderer's lifetime thread
        return FXFG_PAIR_REFUSED;
    }
    const int caller_error = errno;
    bool success = false;
    if (r->call == FXFG_WINE_PAIR_HELLO) {
        if (owned_fd < 0) owned_fd = duplicate_owned_endpoint();
        success = owned_fd >= 0;
    } else if (owned_fd >= 0 && sequence < 64) {
        const struct fxfg_dxmt_provenance proof = {r->xid, r->hwnd, r->view, r->layer};
        success = fxfg_dev_guest_send(owned_fd, &proof, ++sequence, r->call);
    }
    if (!success) atomic_store(&failed, true);
    success = success && !atomic_load(&failed);
    if (success) r->ack = FXFG_WINE_PAIR_ACK;
    atomic_flag_clear(&busy);
    errno = caller_error;
    return success ? 0 : FXFG_PAIR_REFUSED;
}

typedef uint32_t (*fxfg_dev_unix_entry)(void *);
__attribute__((visibility("default")))
const fxfg_dev_unix_entry __wine_unix_call_funcs[] = {pair_entry};
