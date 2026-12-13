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

static inline bool fxfg_broker_socket(int pid, uid_t uid, const char *socket_path,
                                      const struct stat *original)
{
    char path[160];
    struct stat node;
    const char *parts[] = {"/run", "/run/user", socket_path};
    for (unsigned i = 0; i < 3; ++i) {
        const int n = snprintf(path, sizeof path, "/proc/%d/root%s", pid, parts[i]);
        if (n <= 0 || (size_t)n >= sizeof path) return false;
        if (i == 2)
            return fxfg_private_endpoint_child(path, uid, S_IFSOCK, &node)
                && node.st_dev == original->st_dev && node.st_ino == original->st_ino;
        if (lstat(path, &node) || !S_ISDIR(node.st_mode) || node.st_uid || (node.st_mode & 022))
            return false;
    }
    return false;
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
    if (uid == 0 || !fxfg_guest_endpoint_request(token, pid_text, &pid)) return -1;
    struct sockaddr_un address = {.sun_family = AF_UNIX};
    char base[40], dir[sizeof address.sun_path];
    const int b = snprintf(base, sizeof base, "/run/user/%u", (unsigned)uid);
    const int d = snprintf(dir, sizeof dir, "%s/fxfg-window-v1.%s", base, token);
    const int n = snprintf(address.sun_path, sizeof address.sun_path, "%s/wire.sock", dir);
    if (b <= 0 || (size_t)b >= sizeof base || d <= 0 || (size_t)d >= sizeof dir
        || n <= 0 || (size_t)n >= sizeof address.sun_path) return -1;
    struct stat system_run, system_user, owner, scope, original, current;
    if (lstat("/run", &system_run) || !S_ISDIR(system_run.st_mode)
        || lstat("/run/user", &system_user) || !S_ISDIR(system_user.st_mode)
        || !fxfg_private_endpoint_child(base, uid, S_IFDIR, &owner)
        || !fxfg_private_endpoint_child(dir, uid, S_IFDIR, &scope)
        || !fxfg_private_endpoint_child(address.sun_path, uid, S_IFSOCK, &original))
        return -1;

    /* An older kernel or ambiguous endpoint is a refusal, not a reason to
     * downgrade to a PID or a different transport. */
    const int pidfd = (int)syscall(SYS_pidfd_open, pid, 0);
    if (pidfd < 0) return -1;
    int fd = -1;
    const bool matched = system_run.st_uid == uid
        && fxfg_broker_socket(pid, uid, address.sun_path, &original);
    if (fxfg_runtime_parents(uid, system_run.st_uid, system_run.st_mode,
                             system_user.st_uid, system_user.st_mode, matched)
        && fxfg_broker_alive(pidfd))
        fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (fd >= 0) {
        struct ucred peer;
        socklen_t size = sizeof peer;
        if (connect(fd, (const struct sockaddr *)&address,
                    (socklen_t)(offsetof(struct sockaddr_un, sun_path) + (size_t)n + 1))
            || getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &peer, &size) || size != sizeof peer
            || peer.uid != uid || peer.pid != pid || !fxfg_broker_alive(pidfd)
            || !fxfg_private_endpoint_child(address.sun_path, uid, S_IFSOCK, &current)
            || original.st_dev != current.st_dev || original.st_ino != current.st_ino) {
            close(fd);
            fd = -1;
        }
    }
    close(pidfd);
    return fd;
}
#endif
