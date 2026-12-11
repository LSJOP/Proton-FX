"""Qualification for the same-worker XID→Wine HWND→WMTR layer join.

Witness collection is separate. Never populate trust bits from title strings,
host aggregate counters, unauthenticated input, or a first positive frame.
"""
from dataclasses import dataclass

from fxfg_guest_focus import FocusedGame
from fxfg_session import GAME_APP_ID, GameStream, finite, positive_integer


def positive_u32(value):
    return positive_integer(value) and value < 2**32


@dataclass(frozen=True)
class GuestWitness:
    observed_at: float              # same host monotonic receipt clock, not Guest wall clock
    boot: str
    selected_wine_server: str       # opaque verified server instance, not a prefix path guess
    focus_app: int
    window_app: int
    focus_xid: int                  # normalized whole-window XID from the real compositor
    witness_xid: int                # Wine whole-window property, same Xwayland display
    linux_pid: int                  # X11 _NET_WM_PID checked against authenticated /proc
    linux_pid_start: int            # kernel start ticks, protected against PID recycling
    windows_pid: int                # GetWindowThreadProcessId, a different namespace
    hwnd: int                       # nonzero 32-bit Wine user handle
    real_game_process: bool
    exact_wine_server: bool

    def identity(self):
        return (self.boot, self.selected_wine_server, self.focus_xid, self.linux_pid,
                self.linux_pid_start, self.windows_pid, self.hwnd)

    def valid(self):
        return (finite(self.observed_at) and self.observed_at > 0
                and isinstance(self.boot, str) and bool(self.boot)
                and isinstance(self.selected_wine_server, str) and bool(self.selected_wine_server)
                and self.focus_app == self.window_app == GAME_APP_ID
                and self.focus_xid == self.witness_xid
                and all(positive_u32(n) for n in (self.focus_xid, self.linux_pid, self.windows_pid, self.hwnd))
                and positive_integer(self.linux_pid_start)
                and self.real_game_process is True and self.exact_wine_server is True)


def join_guest_wine_witness(focus, *, observed_at, expected_server, reply_server, reply):
    """Join two reads on the independently verified owned Guest channel.

    Both server identifiers must come from that channel's process/namespace
    verification, never from the Wine helper's JSON or from a title string.
    """
    if (not isinstance(focus, FocusedGame) or not isinstance(expected_server, str) or not expected_server
            or reply_server != expected_server or type(reply) is not dict
            or set(reply) != {"schema", "xid", "hwnd", "windows_pid"}
            or type(reply["schema"]) is not int or reply["schema"] != 1
            or not positive_u32(reply["xid"]) or reply["xid"] != focus.xid
            or not positive_u32(reply["hwnd"]) or not positive_u32(reply["windows_pid"])):
        return None
    result = GuestWitness(observed_at, focus.boot, expected_server, GAME_APP_ID, GAME_APP_ID,
                          focus.xid, reply["xid"], focus.linux_pid, focus.linux_start,
                          reply["windows_pid"], reply["hwnd"], True, True)
    return result if result.valid() else None


@dataclass(frozen=True)
class LayerWitness:
    observed_at: float
    worker_pid: int
    hwnd: int                      # actual upstream WMTR call 72, not inferred
    stream: int
    generation: int
    attached: bool
    foreground: bool
    visible: bool


def qualify(before, after, layers, *, worker_pid, max_round_trip=1.0):
    """Require a unique live layer fenced by two matching Guest observations."""
    if (not isinstance(before, GuestWitness) or not isinstance(after, GuestWitness)
            or not before.valid() or not after.valid() or before.identity() != after.identity()
            or not positive_integer(worker_pid) or not finite(max_round_trip)
            or not 0 < after.observed_at - before.observed_at <= max_round_trip <= 2):
        return None
    # Count every attached match before checking foreground so ambiguous layers
    # cannot qualify merely because one is temporarily invisible.
    matches = [layer for layer in layers if isinstance(layer, LayerWitness)
               and layer.worker_pid == worker_pid and layer.hwnd == before.hwnd
               and layer.attached is True]
    if len(matches) != 1:
        return None
    layer = matches[0]
    if (not finite(layer.observed_at) or not before.observed_at < layer.observed_at < after.observed_at
            or layer.foreground is not True or layer.visible is not True
            or not positive_integer(layer.stream) or not positive_integer(layer.generation)):
        return None
    return GameStream(GAME_APP_ID, worker_pid, before.boot, before.linux_pid,
                      before.linux_pid_start, before.focus_xid, layer.stream, layer.generation)
