#ifndef FXFG_GUEST_WINDOW_ENDPOINT_H
#define FXFG_GUEST_WINDOW_ENDPOINT_H

#include <limits.h>
#include <stdbool.h>
#include <stdint.h>

/* Only accept the private Steam layout when both parent directories are
 * private and the socket matches the broker's own trusted /run tree. */
static inline bool fxfg_runtime_parents(unsigned uid, unsigned run_uid, unsigned run_mode,
                                        unsigned user_uid, unsigned user_mode, bool broker_match)
{
    if (!uid) return false;
    if (!run_uid && !user_uid) return !((run_mode | user_mode) & 022);
    return broker_match && run_uid == uid && user_uid == uid
        && (run_mode & 07777) == 0700 && (user_mode & 07777) == 0700;
}

/* These are launch-supplied hints, never proof of the renderer or the peer.
 * Parse a fixed token and a canonical PID before asking the kernel. */
static inline bool fxfg_guest_endpoint_request(const char *token, const char *pid_text,
                                                int *broker_pid)
{
    if (!token || !pid_text || !broker_pid || *pid_text < '1' || *pid_text > '9')
        return false;
    for (unsigned i = 0; i != 32; ++i) {
        const char c = token[i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f')))
            return false;
    }
    if (token[32]) return false;
    unsigned pid = 0;
    for (const char *p = pid_text; *p; ++p) {
        if (*p < '0' || *p > '9') return false;
        const unsigned digit = (unsigned)(*p - '0');
        if (pid > ((unsigned)INT_MAX - digit) / 10) return false;
        pid = pid * 10 + digit;
    }
    if (pid <= 1) return false;
    *broker_pid = (int)pid;
    return true;
}
#endif
