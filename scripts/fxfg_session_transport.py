"""Lifecycle transport for authenticated AppID 553850 and exact WMTR receipts.

This is intentionally not a public file-input CLI. The owned host adapter must
obtain Guest and WMTR records through its authenticated process channels, not
from diagnostic text or host-wide counters.
"""
from dataclasses import dataclass
from pathlib import Path

from fxfg_session import EvidenceWindow, Feedback, GameSession, finite, publish_last_game
from fxfg_window_binding import qualify


@dataclass(frozen=True)
class GuestExit:
    boot: str
    linux_pid: int
    linux_pid_start: int
    # Set by the owned process observer only after verifying this process has
    # exited. A missing window, VM loss, reboot or SSH gap is not a normal exit.
    reason: str
    exited_at_monotonic: float


class SessionTransport:
    def __init__(self, control_directory, *, worker_pid):
        self._control = Path(control_directory)
        self._worker_pid = worker_pid
        self._session = GameSession()
        self._binding = None
        self._binding_interval = None
        self._closed = False

    def bind(self, before, after, layers):
        if self._closed:
            return None
        identity = qualify(before, after, layers, worker_pid=self._worker_pid, max_round_trip=2.0)
        self._binding = identity
        self._binding_interval = ((before.observed_at, after.observed_at) if identity else None)
        # Require a fresh baseline following an uncertain or different binding.
        if identity is None or (self._session.identity is not None and self._session.identity != identity):
            self._session.ingest(None, ())
            if identity is not None:
                self._session.invalid = True
        return identity

    def submit(self, window, receipts):
        if self._closed:
            return self._session.ingest(None, ())
        if (not isinstance(window, EvidenceWindow) or not window.valid() or
                self._binding is None or window.identity != self._binding):
            return self._session.ingest(None, ())
        earlier, later = self._binding_interval
        # Source windows must sit entirely inside the independently witnessed
        # clock interval. Match against a full two-second maximum join, rather
        # than extrapolating one focus snapshot to later feedback.
        if window.start < earlier or window.end > later:
            return self._session.ingest(None, ())
        bounded = []
        for item in receipts:
            if len(bounded) == 4096 or not isinstance(item, Feedback) or item.identity != self._binding:
                return self._session.ingest(None, ())
            bounded.append(item)
        return self._session.ingest(window, bounded)

    def exit(self, observed):
        if self._closed:
            return False
        self._closed = True
        identity = self._session.identity
        if (identity is None or not isinstance(observed, GuestExit) or
                observed.reason != "exit" or not finite(observed.exited_at_monotonic) or
                self._session.end is None or observed.exited_at_monotonic < self._session.end or
                (observed.boot, observed.linux_pid, observed.linux_pid_start) !=
                (identity.guest_boot, identity.guest_pid, identity.guest_pid_start)):
            return False
        return publish_last_game(self._control, self._session.summary(identity))
