#ifndef FXFG_GUEST_WINDOW_ENDPOINT_LINUX_H
#define FXFG_GUEST_WINDOW_ENDPOINT_LINUX_H

#include "FXFGGuestWindowEndpoint.h"
#include <poll.h>
#include <stdio.h>
#include <sys/syscall.h>

static inline bool fxfg_broker_alive(int pidfd)
{
    struct pollfd p = {.fd = pidfd, .events = POLLIN};
    return poll(&p, 1, 0) == 0;
}

static inline bool fxfg_private_endpoint_child(const char *path, uid_t uid, mode_t type,
                                               struct stat *result)
{
    return lstat(path, result) == 0 && (result->st_mode & S_IFMT) == type
        && result->st_uid == uid && !(result->st_mode & 077);
}

/* A single-UID Steam user namespace cannot represent the broker's root
 * directory owner. Compare the kernel peer handle with the pinned live PID
 * instead of walking /proc/<broker>/root across namespaces. */
static inline bool fxfg_same_peer(int fd, int expected)
{
#ifndef SO_PEERPIDFD
#define SO_PEERPIDFD 77
#endif
    int peer = -1;
    socklen_t length = sizeof peer;
    if (getsockopt(fd, SOL_SOCKET, SO_PEERPIDFD, &peer, &length) || peer < 0) return false;
    struct stat a, b;
    const bool same = length == sizeof peer && !fstat(peer, &a) && !fstat(expected, &b)
        && a.st_dev == b.st_dev && a.st_ino == b.st_ino
        && fxfg_broker_alive(peer) && fxfg_broker_alive(expected);
    close(peer);
    return same;
}

static inline int fxfg_endpoint_refused(char stage)
{
    char reason[] = "FXFG endpoint refusal 0\n";
    reason[sizeof reason - 3] = stage;
    (void)write(STDERR_FILENO, reason, sizeof reason - 1);
    return -1;
}

/* This only establishes the outbound half of the existing bounded graphics
 * witness channel. The receiving broker still has to authenticate the title,
 * loaded variant, VM boot and window, and issue/revoke Host admission. */
static inline int fxfg_guest_window_endpoint(void)
{
    const uid_t uid = geteuid();
    const char *token = getenv("FXFG_WINDOW_SESSION_V1");
    const char *pid_text = getenv("FXFG_WINDOW_BROKER_PID_V1");
    int pid;
    if (uid == 0 || !fxfg_guest_endpoint_request(token, pid_text, &pid)) return fxfg_endpoint_refused('1');
    struct sockaddr_un address = {.sun_family = AF_UNIX};
    char base[40], dir[sizeof address.sun_path];
    const int b = snprintf(base, sizeof base, "/run/user/%u", (unsigned)uid);
    const int d = snprintf(dir, sizeof dir, "%s/fxfg-window-v1.%s", base, token);
    const int n = snprintf(address.sun_path, sizeof address.sun_path, "%s/wire.sock", dir);
    if (b <= 0 || (size_t)b >= sizeof base || d <= 0 || (size_t)d >= sizeof dir
        || n <= 0 || (size_t)n >= sizeof address.sun_path) return fxfg_endpoint_refused('2');
    struct stat system_run, system_user, owner, scope, original, current;
    if (lstat("/run", &system_run) || !S_ISDIR(system_run.st_mode)
        || lstat("/run/user", &system_user) || !S_ISDIR(system_user.st_mode)
        || !fxfg_private_endpoint_child(base, uid, S_IFDIR, &owner)
        || !fxfg_private_endpoint_child(dir, uid, S_IFDIR, &scope)
        || !fxfg_private_endpoint_child(address.sun_path, uid, S_IFSOCK, &original))
        return fxfg_endpoint_refused('3');

    /* An older kernel or ambiguous endpoint is a refusal, not a reason to
     * downgrade to a PID or a different transport. */
    const int pidfd = (int)syscall(SYS_pidfd_open, pid, 0);
    if (pidfd < 0) return fxfg_endpoint_refused('4');
    int fd = -1;
    const bool isolated = system_run.st_uid == uid;
    if (fxfg_runtime_parents(uid, system_run.st_uid, system_run.st_mode,
                             system_user.st_uid, system_user.st_mode)
        && fxfg_broker_alive(pidfd))
        fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    char stage = '5';
    if (fd >= 0) {
        stage = '6';
        struct ucred peer;
        socklen_t size = sizeof peer;
        if (connect(fd, (const struct sockaddr *)&address,
                    (socklen_t)(offsetof(struct sockaddr_un, sun_path) + (size_t)n + 1))
            || getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &peer, &size) || size != sizeof peer
            || peer.uid != uid || peer.pid != pid || !fxfg_broker_alive(pidfd)
            || (isolated && !fxfg_same_peer(fd, pidfd))
            || !fxfg_private_endpoint_child(address.sun_path, uid, S_IFSOCK, &current)
            || original.st_dev != current.st_dev || original.st_ino != current.st_ino) {
            close(fd);
            fd = -1;
        }
    }
    close(pidfd);
    return fd < 0 ? fxfg_endpoint_refused(stage) : fd;
}
#endif
