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
        self._admission = None
        self._admitted_at = None

    def _revoke(self):
        self._admission = self._admitted_at = None

    def bind(self, before, after, layers):
        if self._closed:
            return None
        identity = qualify(before, after, layers, worker_pid=self._worker_pid, max_round_trip=2.0)
        self._binding = identity
        self._binding_interval = ((before.observed_at, after.observed_at) if identity else None)
        # Require a fresh baseline following an uncertain or different binding.
        if identity is None or (self._session.identity is not None and self._session.identity != identity):
            self._revoke()
            self._session.ingest(None, ())
            if identity is not None:
                self._session.invalid = True
        return identity

    def submit(self, window, receipts):
        if self._closed:
            return self._session.ingest(None, ())
        # A new qualified OFF window may issue precisely one fresh admission.
        # A gap, generation change or ON receipt cannot preserve an old one.
        self._revoke()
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
        if self._session.end is not None and window.start > self._session.end + .001:
            # The 10-second admission must cover continuous bound evidence,
            # not six short islands separated by unsampled time.
            self._session.ingest(None, ())
        rates, baseline = self._session.ingest(window, bounded)
        if baseline:
            self._admission = object()
            self._admitted_at = later
        return rates, baseline

    def current_enable_admission(self):
        """An in-process, single-use capability, never persisted or serialized."""
        return self._admission

    def consume_enable_admission(self, capability, *, now, current_stream, requested):
        """Require authenticated current OFF lease; preference is not authority.

        The owned process caller must get current_stream via bind() on actual
        authenticated witnesses. Never call this using an aggregate identity.
        """
        granted = (not self._closed and capability is not None and capability is self._admission
                   and requested is False and self._binding_interval is not None
                   and current_stream == self._binding == self._session.identity
                   and finite(now) and self._admitted_at is not None
                   and self._admitted_at <= self._binding_interval[1] <= now
                   and now - self._admitted_at <= 2)
        self._revoke()
        return granted

    def exit(self, observed):
        if self._closed:
            return False
        self._closed = True
        self._revoke()
        identity = self._session.identity
        if (identity is None or not isinstance(observed, GuestExit) or
                observed.reason != "exit" or not finite(observed.exited_at_monotonic) or
                self._session.end is None or observed.exited_at_monotonic < self._session.end or
                (observed.boot, observed.linux_pid, observed.linux_pid_start) !=
                (identity.guest_boot, identity.guest_pid, identity.guest_pid_start)):
            return False
        return publish_last_game(self._control, self._session.summary(identity))
