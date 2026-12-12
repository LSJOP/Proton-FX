"""Lifecycle transport for authenticated AppID 553850 and exact WMTR receipts.

This is intentionally not a public file-input CLI. The owned host adapter must
obtain Guest and WMTR records through its authenticated process channels, not
from diagnostic text or host-wide counters.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from uuid import UUID

from fxfg_session import EvidenceWindow, Feedback, GameSession, finite, publish_last_game
from fxfg_window_binding import LayerWitness, positive_u32, qualify
from fxfg_wmtr_binding import OwnedAttachmentJournal, WorkerIncarnation, native_dev_snapshot


@lru_cache(maxsize=1)
def _wmtr_host_clock():
    if sys.platform != "darwin":
        raise RuntimeError("WMTR receipts require a native macOS host clock")
    import ctypes
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")

    class Timebase(ctypes.Structure):
        _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]

    timebase = Timebase()
    lib.mach_timebase_info.argtypes = [ctypes.POINTER(Timebase)]
    lib.mach_timebase_info.restype = ctypes.c_int
    if lib.mach_timebase_info(ctypes.byref(timebase)) or not timebase.numer or not timebase.denom:
        raise RuntimeError("Unable to read the macOS host clock scale")
    lib.mach_absolute_time.argtypes = []
    lib.mach_absolute_time.restype = ctypes.c_uint64
    return lib.mach_absolute_time, timebase.numer, timebase.denom


def wmtr_host_seconds():
    """Timestamp host arrivals against CACurrentMediaTime, never Guest uptime.

    Use before and after authenticated reads to bracket native receipts. A
    process-relative Python monotonic clock is fine for timeouts, but its
    origin may differ and it cannot timestamp this cross-process evidence.
    """
    ticks, numerator, denominator = _wmtr_host_clock()
    return ticks() * numerator / denominator / 1_000_000_000


@dataclass(frozen=True)
class GuestExit:
    boot: str
    linux_pid: int
    linux_pid_start: int
    # Set by the owned process observer only after verifying this process has
    # exited. A missing window, VM loss, reboot or SSH gap is not a normal exit.
    reason: str
    exited_at_monotonic: float


def canonical_nonce(value):
    try:
        return type(value) is str and str(UUID(value)) == value
    except ValueError:
        return False


class SessionTransport:
    def __init__(self, control_directory, *, worker_pid):
        self._control = Path(control_directory)
        self._worker_pid = worker_pid
        self._session = GameSession()
        self._binding = None
        self._hwnd = None
        self._dev_tag = None
        self._binding_interval = None
        self._closed = False
        self._admission = None
        self._admitted_at = None
        self._last_batch = None
        self._bound_from_native = False
        self._worker_nonce = None
        self._owned_baseline_sequence = None
        self._off_proof_mode = None

    def _revoke(self):
        self._admission = self._admitted_at = self._owned_baseline_sequence = None

    def bind(self, before, after, layers):
        if self._closed:
            return None
        identity = qualify(before, after, layers, worker_pid=self._worker_pid, max_round_trip=2.0)
        self._bound_from_native = False
        self._binding = identity
        self._dev_tag = None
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
        if type(layers) is not list or len(layers) != 1 or not finite(closed) or closed <= 0:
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

    def submit(self, window, receipts, *, off_lower_bound=False):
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
        rates, baseline = self._session.ingest(window, bounded, off_lower_bound=off_lower_bound)
        if baseline:
            self._admission = object()
            self._admitted_at = later
        return rates, baseline

    def submit_wmtr_batches(self, window, *, verified_worker_pid, snapshots, off_lower_bound=False):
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
                or (off_lower_bound and (self._dev_tag is None or window.requested
                                         or window.render_complete or window.presentation_complete))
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
                if (len(layers) != 1
                        or (self._dev_tag is not None and
                            (snapshot.get("dev_attach_tags_valid") is not True
                             or native.get("dev_attach_tag") != self._dev_tag))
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
        return self.submit(window, prepared, off_lower_bound=off_lower_bound)

    def _bind_owned_dev(self, before, after, worker, journal, status):
        if (self._closed or type(worker) is not WorkerIncarnation or worker.pid != self._worker_pid
                or type(journal) is not OwnedAttachmentJournal):
            return None
        snapshot = native_dev_snapshot(worker, status)
        stream = journal.qualify(before, after, snapshot)
        if stream is None:
            return None
        layers = status["wmtr_session_receipts"]["layers"]
        hwnd = layers[0].get("hwnd")
        if not positive_u32(hwnd) or (self._session.identity is not None and self._session.identity != stream):
            return None
        self._binding, self._hwnd = stream, hwnd
        self._bound_from_native = True
        self._binding_interval = before.observed_at, after.observed_at
        self._dev_tag = snapshot.layers[0].token
        return stream

    def submit_owned_off_window(self, before, after, *, verified_worker_pid, off_held, statuses,
                                dev_worker=None, dev_journal=None):
        """Produce one verified OFF window from authentic, consecutive worker statuses.

        The owner must independently hold the exact worker lease and verify
        the same scoped OFF control stays unchanged for the entire interval.
        No arbitrary frame-rate estimates or caller-defined bin boundaries.
        """
        def refuse():
            # The rejected batch breaks the continuous OFF span immediately.
            # The next independently proven window may start a new span.
            self._last_batch = None
            self.bind(None, None, ())
            return self._session.ingest(None, ())

        if (off_held is not True or type(verified_worker_pid) is not int
                or verified_worker_pid != self._worker_pid
                or not isinstance(statuses, (list, tuple)) or not 1 <= len(statuses) <= 16):
            return refuse()
        batches = []
        nonce = self._worker_nonce
        supplied_nonces = []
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
            supplied_nonces.append(state.get("worker_nonce"))
        if nonce is not None or any(value is not None for value in supplied_nonces):
            nonce = nonce or supplied_nonces[0]
            if not canonical_nonce(nonce) or any(value != nonce for value in supplied_nonces):
                return refuse()
        mode = "dev" if dev_worker is not None or dev_journal is not None else "wine"
        if self._off_proof_mode is not None and self._off_proof_mode != mode:
            return refuse()
        if mode == "dev":
            stream = self._bind_owned_dev(before, after, dev_worker, dev_journal, statuses[-1])
            if stream is None:
                return refuse()
        else:
            stream = self.bind_worker_snapshot(before, after, verified_worker_pid=verified_worker_pid,
                                               snapshot=batches[-1])
            if stream is None:
                return refuse()
        self._off_proof_mode = mode
        start, stop = batches[0].get("opened_at"), batches[-1].get("closed_at")
        # DEV callbacks carry occurrence timestamps, while batches close on
        # delivery. Use only a lower bound for admission, not FPS reporting.
        dev_lower_bound = mode == "dev"
        window = EvidenceWindow(stream, start, stop, True, True, True, False,
                                not dev_lower_bound, not dev_lower_bound)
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
                if (not finite(stamp) or stamp >= closed or
                    (stamp < opened and (not dev_lower_bound or opened - stamp > .1))
                    or (dev_lower_bound and row.get("kind") == "generated")):
                    # DEV only tolerates a bounded arrival delay and never
                    # treats the evidence as complete presented FPS.
                    return refuse()
        rates, admitted = self.submit_wmtr_batches(window, verified_worker_pid=verified_worker_pid,
                                                   snapshots=batches, off_lower_bound=dev_lower_bound)
        if self._last_batch:
            self._worker_nonce = nonce
            if admitted and nonce:
                self._owned_baseline_sequence = self._last_batch[0]
        return rates, admitted

    def stream_for_claim(self):
        return self._binding if self._bound_from_native else None

    def publish_worker_claim(self, capability, *, now, current_stream, verified_worker_pid, status):
        """Publish to a verified owned worker without setting the user's enabled preference.

        The owned adapter independently verifies the process and endpoint;
        this safety check is deliberately not a diagnostic file-input CLI.
        """
        measured = self._owned_baseline_sequence
        snapshot = status.get("wmtr_session_receipts") if type(status) is dict else None
        seen = snapshot.get("sequence") if type(snapshot) is dict else None
        layers = snapshot.get("layers") if type(snapshot) is dict else None
        if (not self._bound_from_native or measured is None or self._last_batch is None
                or not canonical_nonce(self._worker_nonce) or type(verified_worker_pid) is not int
                or verified_worker_pid != self._worker_pid or type(status) is not dict
                or type(status.get("worker_pid")) is not int or status["worker_pid"] != verified_worker_pid
                or any(type(status.get(k)) is not int or status[k] != value for k, value in
                       (("schema", 1), ("vendor_dispatch_abi", 1), ("vendor_dispatch_slots", 147)))
                or status.get("worker_nonce") != self._worker_nonce
                or current_stream is None or current_stream != self._binding
                or type(layers) is not list or len(layers) != 1 or type(layers[0]) is not dict
                or type(layers[0].get("layer")) is not int or layers[0]["layer"] != current_stream.layer_stream
                or type(layers[0].get("hwnd")) is not int or layers[0]["hwnd"] != self._hwnd
                or (self._dev_tag is not None and (snapshot.get("dev_attach_tags_valid") is not True
                    or layers[0].get("dev_attach_tag") != self._dev_tag))
                or layers[0].get("visible") is not True or layers[0].get("foreground") is not True
                or snapshot.get("scope") != "unqualified_wmtr_receipts"
                or type(snapshot.get("loss")) is not int or snapshot["loss"]
                or status.get("state") != "disabled" or status.get("requested") is not False
                or status.get("active") is not False or type(seen) is not int
                or not measured <= seen <= measured + 4):
            self._revoke()
            return False
        if not self.consume_enable_admission(capability, now=now, current_stream=current_stream,
                                             requested=False):
            return False
        path = self._control
        try:
            mode = path.stat()
            if path.resolve() != path or not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o077:
                return False
            claim = dict(schema=1, worker_pid=verified_worker_pid, worker_nonce=self._worker_nonce,
                         layer=current_stream.layer_stream, receipt_sequence=measured)
            with tempfile.NamedTemporaryFile(mode="w", dir=path, delete=False) as tmp:
                pending = Path(tmp.name)
                try:
                    json.dump(claim, tmp, separators=(",", ":"), allow_nan=False)
                    tmp.flush()
                    os.fsync(tmp.fileno())
                    tmp.close()
                    os.replace(pending, path / "target.json")
                finally:
                    pending.unlink(missing_ok=True)
            return True
        except OSError:
            return False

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
