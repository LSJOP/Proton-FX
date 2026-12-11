"""Lifecycle transport for authenticated AppID 553850 and exact WMTR receipts.

This is intentionally not a public file-input CLI. The owned host adapter must
obtain Guest and WMTR records through its authenticated process channels, not
from diagnostic text or host-wide counters.
"""
from dataclasses import dataclass
from pathlib import Path

from fxfg_session import EvidenceWindow, Feedback, GameSession, finite, publish_last_game
from fxfg_window_binding import LayerWitness, positive_u32, qualify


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
        self._hwnd = None
        self._binding_interval = None
        self._closed = False
        self._admission = None
        self._admitted_at = None
        self._last_batch = None
        self._bound_from_native = False

    def _revoke(self):
        self._admission = self._admitted_at = None

    def bind(self, before, after, layers):
        if self._closed:
            return None
        identity = qualify(before, after, layers, worker_pid=self._worker_pid, max_round_trip=2.0)
        self._bound_from_native = False
        self._binding = identity
        self._hwnd = before.hwnd if identity else None
        self._binding_interval = ((before.observed_at, after.observed_at) if identity else None)
        # Require a fresh baseline following an uncertain or different binding.
        if identity is None or (self._session.identity is not None and self._session.identity != identity):
            self._revoke()
            self._session.ingest(None, ())
            if identity is not None:
                self._session.invalid = True
        return identity

    def bind_worker_snapshot(self, before, after, *, verified_worker_pid, snapshot):
        """Bind on real AppKit window evidence only after independent worker/Guest proof."""
        def refuse():
            return self.bind(None, None, ())

        if (type(verified_worker_pid) is not int or verified_worker_pid != self._worker_pid
                or type(snapshot) is not dict or snapshot.get("scope") != "unqualified_wmtr_receipts"):
            return refuse()
        layers, closed = snapshot.get("layers"), snapshot.get("closed_at")
        if type(layers) is not list or len(layers) > 32 or not finite(closed) or closed <= 0:
            return refuse()
        witnesses = []
        identities = set()
        for row in layers:
            if type(row) is not dict:
                return refuse()
            hwnd, generation, at = row.get("hwnd"), row.get("layer"), row.get("observed_at")
            visible, foreground = row.get("visible"), row.get("foreground")
            if (not positive_u32(hwnd) or type(generation) is not int or generation <= 0
                    or generation in identities or not finite(at) or not 0 <= at <= closed
                    or type(visible) is not bool or type(foreground) is not bool):
                return refuse()
            identities.add(generation)
            witnesses.append(LayerWitness(at, verified_worker_pid, hwnd, generation, generation,
                                          True, foreground, visible))
        identity = self.bind(before, after, witnesses)
        self._bound_from_native = identity is not None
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

    def submit_wmtr_batches(self, window, *, verified_worker_pid, snapshots):
        """Consume actual owned-worker receipts, not legacy FX counters.

        The caller's process/endpoint lease must independently establish
        verified_worker_pid. Batches never carry authority (focus, AppID,
        authenticated marks); those belong exclusively to bind().
        """
        def refuse():
            self._revoke()
            self._last_batch = None
            return self._session.ingest(None, ())

        if (self._closed or self._binding is None or verified_worker_pid != self._worker_pid
                or not isinstance(window, EvidenceWindow) or window.identity != self._binding
                or not isinstance(snapshots, (tuple, list)) or not 1 <= len(snapshots) <= 16):
            return refuse()
        prepared = []
        previous = self._last_batch
        first_open = last_close = None
        for snapshot in snapshots:
            if type(snapshot) is not dict or snapshot.get("scope") != "unqualified_wmtr_receipts":
                return refuse()
            sequence, loss = snapshot.get("sequence"), snapshot.get("loss")
            opened, closed = snapshot.get("opened_at"), snapshot.get("closed_at")
            layers, frames = snapshot.get("layers"), snapshot.get("frames")
            if (type(sequence) is not int or sequence <= 1 or type(loss) is not int or loss
                    or not finite(opened) or not finite(closed) or not 0 < opened < closed
                    or closed - opened > 1 or type(layers) is not list or len(layers) > 32
                    or type(frames) is not list or len(frames) > 2048
                    or any(type(layer) is not dict for layer in layers)):
                return refuse()
            if previous and (sequence != previous[0] + 1 or opened != previous[1]):
                return refuse()
            matching = [layer for layer in layers if layer.get("layer") == self._binding.layer_stream]
            if (len(matching) != 1 or type(matching[0].get("hwnd")) is not int
                    or matching[0]["hwnd"] != self._hwnd):
                return refuse()
            if self._bound_from_native:
                native = matching[0]
                at = native.get("observed_at")
                if (len([row for row in layers if row.get("hwnd") == self._hwnd]) != 1
                        or native.get("visible") is not True or native.get("foreground") is not True
                        or not finite(at) or not 0 <= closed - at <= 0.75):
                    return refuse()
            previous = (sequence, closed)
            first_open = opened if first_open is None else first_open
            last_close = closed
            for data in frames:
                if type(data) is not dict:
                    return refuse()
                if data.get("layer") != self._binding.layer_stream:
                    continue
                frame, kind, when = data.get("frame"), data.get("kind"), data.get("time")
                if (type(frame) is not int or frame < 1 or kind not in ("render", "real", "generated")
                        or not finite(when) or len(prepared) >= 4096):
                    return refuse()
                if window.start <= when < window.end:
                    prepared.append(Feedback(self._binding, frame, kind, when))
        if first_open > window.start or last_close < window.end:
            return refuse()
        self._last_batch = previous
        return self.submit(window, prepared)

    def submit_owned_off_window(self, before, after, *, verified_worker_pid, off_held, statuses):
        """Produce one verified OFF window from authentic, consecutive worker statuses.

        The owner must independently hold the exact worker lease and verify
        the same scoped OFF control stays unchanged for the entire interval.
        No arbitrary frame-rate estimates or caller-defined bin boundaries.
        """
        def refuse():
            self.bind(None, None, ())
            return self._session.ingest(None, ())

        if (off_held is not True or type(verified_worker_pid) is not int
                or verified_worker_pid != self._worker_pid
                or not isinstance(statuses, (list, tuple)) or not 1 <= len(statuses) <= 16):
            return refuse()
        batches = []
        for state in statuses:
            if (type(state) is not dict
                    or any(type(state.get(k)) is not int or state[k] != value for k, value in
                           (("schema", 1), ("worker_pid", verified_worker_pid),
                            ("vendor_dispatch_abi", 1), ("vendor_dispatch_slots", 147)))
                    or state.get("state") != "disabled" or state.get("requested") is not False
                    or state.get("active") is not False):
                return refuse()
            batch = state.get("wmtr_session_receipts")
            if type(batch) is not dict:
                return refuse()
            batches.append(batch)
        stream = self.bind_worker_snapshot(before, after, verified_worker_pid=verified_worker_pid,
                                           snapshot=batches[-1])
        if stream is None:
            return self._session.ingest(None, ())
        start, stop = batches[0].get("opened_at"), batches[-1].get("closed_at")
        window = EvidenceWindow(stream, start, stop, True, True, True, False, True, True)
        if (not window.valid() or start < before.observed_at or stop > after.observed_at):
            return refuse()
        for batch in batches:
            opened, closed, frames = batch.get("opened_at"), batch.get("closed_at"), batch.get("frames")
            if (not finite(opened) or not finite(closed) or type(frames) is not list
                    or len(frames) > 2048):
                return refuse()
            for row in frames:
                if type(row) is not dict:
                    return refuse()
                if row.get("layer") != stream.layer_stream:
                    continue
                stamp = row.get("time")
                if not finite(stamp) or not opened <= stamp < closed:
                    # A late callback cannot make two adjacent windows look
                    # complete. Reject rather than undercounting either one.
                    return refuse()
        return self.submit_wmtr_batches(window, verified_worker_pid=verified_worker_pid, snapshots=batches)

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

    def confirm_exit(self, observed):
        """Verify the observed exit without producing an FPS/history record."""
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
        return True

    def exit(self, observed):
        """Optionally publish a qualified statistics record after normal exit."""
        if not self.confirm_exit(observed):
            return False
        return publish_last_game(self._control, self._session.summary(self._session.identity))
