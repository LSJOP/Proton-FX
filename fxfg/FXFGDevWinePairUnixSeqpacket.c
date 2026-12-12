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
#include <stddef.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/un.h>

#if defined(FXFG_GUEST_WINDOW_SESSION)
#include "FXFGGuestWindowEndpointLinux.h"
#endif

_Static_assert(sizeof(struct fxfg_wine_pair_request) == 56, "DEV paired record ABI");
enum { FXFG_PAIR_REFUSED = 0xc0000001u };

static atomic_flag busy = ATOMIC_FLAG_INIT;
static atomic_bool failed;
static int owned_fd = -1;
static unsigned sequence;

/* The archived DEV endpoint is unchanged. The candidate endpoint uses a
 * per-session scope and requires a live, kernel-identified peer instead.
 * Both fail closed on connect; neither blocks or retries on the renderer. */
static int duplicate_owned_endpoint(void)
{
#if defined(FXFG_GUEST_WINDOW_SESSION)
    return fxfg_guest_window_endpoint();
#else
    const uid_t uid = geteuid();
    static const char root[] = "/run/user/1000/fxfg-dev-pair-fixture";
    static const char path[] = "/run/user/1000/fxfg-dev-pair-fixture/wire.sock";
    struct stat st;
    if (uid != 1000 || lstat(root, &st) || !S_ISDIR(st.st_mode)
        || st.st_uid != uid || (st.st_mode & 077) || lstat(path, &st)
        || !S_ISSOCK(st.st_mode) || st.st_uid != uid || (st.st_mode & 077))
        return -1;
    struct sockaddr_un addr = {.sun_family = AF_UNIX};
    _Static_assert(sizeof path <= sizeof addr.sun_path, "DEV address length");
    memcpy(addr.sun_path, path, sizeof path);
    const int fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (fd < 0) return -1;
    struct ucred cred;
    socklen_t n = sizeof cred;
    if (connect(fd, (void *)&addr, offsetof(struct sockaddr_un, sun_path) + sizeof path)
        || getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &cred, &n) || n != sizeof cred
        || cred.uid != uid || cred.pid <= 0) {
        close(fd);
        return -1;
    }
    return fd;
#endif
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
