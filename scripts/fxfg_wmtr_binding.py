"""Post-verification boundary for the DEV WMTR 72/73 ownership route.

Only an owned adapter may construct these records. It must verify Guest
boot/PID/start against the sender's kernel identity in the correct namespace,
and the Host endpoint against independently held worker PID/nonce. Merely
parsing a trace, packet, or JSON is not verification. This deliberately has
no live producer, CLI, statistics side effect, or path to target.json.
"""
from dataclasses import dataclass
import hashlib
import hmac
import re
import struct
from uuid import UUID

from fxfg_guest_focus import FocusedGame
from fxfg_session import GAME_APP_ID, GameStream, finite, positive_integer
from fxfg_window_binding import positive_u32


_TOKEN = re.compile(r"[0-9a-f]{64}\Z")
_MAX_LIFECYCLE_EVENTS = 64


def _uuid(value):
    try:
        return type(value) is str and str(UUID(value)) == value
    except ValueError:
        return False


def _token(value):
    return type(value) is str and _TOKEN.fullmatch(value) is not None


def private_wire_tag(key, hwnd, view, layer):
    """Hash the exact successful call-72 result inside the verified owner.

    Accept values only from the privately received, kernel-bound DEV producer.
    Never persist raw handles or accept this helper as process authentication.
    The independently started Host worker gets a fresh key for one epoch.
    """
    if (type(key) is not bytes or len(key) != 32 or not any(key)
            or not positive_u32(hwnd)
            or not all(positive_integer(handle) and handle < 2**64 for handle in (view, layer))):
        return None
    return hmac.new(key, struct.pack(">8sQQQ", b"FXFGW72\x01", hwnd, view, layer), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class WorkerIncarnation:
    pid: int
    nonce: str

    def valid(self):
        return positive_integer(self.pid) and _uuid(self.nonce)


@dataclass(frozen=True)
class GuestProcess:
    boot: str
    pid: int
    start: int

    def valid(self):
        return _uuid(self.boot) and positive_u32(self.pid) and positive_integer(self.start)


@dataclass(frozen=True)
class GuestLayerEvent:
    # Exact worker endpoint and kernel-authenticated writer, not wire fields.
    worker: WorkerIncarnation
    process: GuestProcess
    sequence: int
    call: int
    token: str
    xid: int


@dataclass(frozen=True)
class PrivateGuestWire:
    # This object is constructed only after the owner proves the sender is
    # this exact Linux boot/process. The sender's own PID claims are not proof.
    worker: WorkerIncarnation
    process: GuestProcess
    sequence: int
    call: int
    xid: int
    hwnd: int
    view: int
    layer: int


@dataclass(frozen=True)
class GuestBindingSample:
    focus: FocusedGame
    observed_at: float     # Host monotonic time when the owned query completed
    producer_xid: int      # Independently observed XID of this exact swapchain
    token: str
    lifecycle_sequence: int   # Count after adapter drains the owned records


@dataclass(frozen=True)
class NativeLayer:
    generation: int
    token: str
    visible: bool
    foreground: bool
    observed_at: float


@dataclass(frozen=True)
class NativeSnapshot:
    worker: WorkerIncarnation
    sequence: int
    loss: int
    closed_at: float
    layers: tuple          # All attached layers, including hidden ones


def native_dev_snapshot(worker, status):
    """Translate status only after its exact worker endpoint is independently verified."""
    if (type(worker) is not WorkerIncarnation or not worker.valid() or type(status) is not dict
            or any(type(status.get(k)) is not int or status[k] != expected
                   for k, expected in (("schema", 1), ("worker_pid", worker.pid),
                                       ("vendor_dispatch_abi", 1), ("vendor_dispatch_slots", 147)))
            or status.get("worker_nonce") != worker.nonce):
        return None
    receipts = status.get("wmtr_session_receipts")
    if (type(receipts) is not dict or receipts.get("scope") != "unqualified_wmtr_receipts"
            or type(receipts.get("sequence")) is not int or receipts["sequence"] <= 0
            or type(receipts.get("loss")) is not int or receipts["loss"] < 0
            or not finite(receipts.get("closed_at")) or receipts["closed_at"] <= 0
            or type(receipts.get("dev_attach_tags_valid")) is not bool):
        return None
    if not receipts["dev_attach_tags_valid"] or receipts["loss"]:
        return NativeSnapshot(worker, receipts["sequence"], max(1, receipts["loss"]), receipts["closed_at"], ())
    layers = receipts.get("layers")
    if type(layers) is not list or len(layers) > 32:
        return None
    rows = []
    for row in layers:
        if (type(row) is not dict or not positive_integer(row.get("layer"))
                or not _token(row.get("dev_attach_tag")) or not finite(row.get("observed_at"))
                or type(row.get("visible")) is not bool or type(row.get("foreground")) is not bool):
            return None
        rows.append(NativeLayer(row["layer"], row["dev_attach_tag"], row["visible"],
                                row["foreground"], row["observed_at"]))
    return NativeSnapshot(worker, receipts["sequence"], 0, receipts["closed_at"], tuple(rows))


class OwnedAttachmentJournal:
    """One bounded boot/process/worker epoch, opened before the first call 72.

    The channel must detect loss; on backpressure, disconnect, or event
    truncation the adapter must invalidate the epoch before accepting more
    proof. The token is a per-successful-create tag agreed on both sides (not
    an object address, HWND, or a reusable hash of them). Call 73 and context
    teardown retire it. Missing exact XID provenance never qualifies.
    """

    def __init__(self, worker, process):
        if (type(worker) is not WorkerIncarnation or not worker.valid()
                or type(process) is not GuestProcess or not process.valid()):
            raise ValueError("invalid epoch")
        self._worker = worker
        self._process = process
        self._sequence = 0
        self._active = {}
        self._retired = set()
        self._valid = True
        self._last_host = None
        self._last_snapshot = None

    def invalidate(self):
        self._valid = False
        self._active.clear()

    def record_private_wire(self, event, key):
        """Compute the tag privately; never give the raw Host handles to a sink."""
        if type(event) is not PrivateGuestWire:
            self.invalidate()
            return False
        tag = private_wire_tag(key, event.hwnd, event.view, event.layer)
        return self.record(GuestLayerEvent(event.worker, event.process, event.sequence,
                                          event.call, tag, event.xid))

    def record(self, event):
        if (not self._valid or type(event) is not GuestLayerEvent
                or type(event.worker) is not WorkerIncarnation or not event.worker.valid()
                or event.worker != self._worker
                or type(event.process) is not GuestProcess or not event.process.valid()
                or event.process != self._process
                or type(event.sequence) is not int
                or event.sequence != self._sequence + 1
                or event.sequence > _MAX_LIFECYCLE_EVENTS
                or type(event.call) is not int or event.call not in (72, 73)
                or not _token(event.token) or not positive_u32(event.xid)):
            self.invalidate()
            return False
        token = event.token
        if event.call == 72:
            if token in self._active or token in self._retired:
                self.invalidate()
                return False
            self._active[token] = event.xid
        else:
            if self._active.get(token) != event.xid:
                self.invalidate()
                return False
            del self._active[token]
            self._retired.add(token)
        self._sequence = event.sequence
        return True

    def _fresh_sample(self, sample, token):
        if (type(sample) is not GuestBindingSample or type(sample.focus) is not FocusedGame
                or not finite(sample.observed_at) or sample.observed_at <= 0
                or not _token(sample.token) or sample.token != token
                or type(sample.lifecycle_sequence) is not int
                or sample.lifecycle_sequence != self._sequence
                or not positive_u32(sample.producer_xid)
                or not positive_u32(sample.focus.xid)
                or sample.producer_xid != sample.focus.xid
                or sample.producer_xid != self._active[token]):
            return False
        process = GuestProcess(sample.focus.boot, sample.focus.linux_pid, sample.focus.linux_start)
        return process.valid() and process == self._process

    def qualify(self, before, after, snapshot):
        """Return fresh exact-layer identity only; not a persistent admission."""
        if (not self._valid or type(snapshot) is not NativeSnapshot
                or type(snapshot.worker) is not WorkerIncarnation or not snapshot.worker.valid()
                or snapshot.worker != self._worker
                or type(snapshot.sequence) is not int or snapshot.sequence <= 0
                or type(snapshot.loss) is not int or not finite(snapshot.closed_at)
                or snapshot.closed_at <= 0):
            return None
        if snapshot.loss != 0:
            self.invalidate()
            return None
        if self._last_snapshot and (snapshot.sequence <= self._last_snapshot[0]
                                    or snapshot.closed_at <= self._last_snapshot[1]):
            return None
        self._last_snapshot = snapshot.sequence, snapshot.closed_at
        if len(self._active) != 1 or type(snapshot.layers) is not tuple or len(snapshot.layers) != 1:
            return None
        token = next(iter(self._active))
        layer = snapshot.layers[0]
        if (type(layer) is not NativeLayer or not positive_integer(layer.generation)
                or not _token(layer.token) or layer.token != token
                or layer.visible is not True or layer.foreground is not True
                or not finite(layer.observed_at)
                or not self._fresh_sample(before, token) or not self._fresh_sample(after, token)
                or before.focus != after.focus
                or not before.observed_at < layer.observed_at <= snapshot.closed_at < after.observed_at
                or after.observed_at - before.observed_at > 2
                or snapshot.closed_at - layer.observed_at > .75):
            return None
        if self._last_host:
            last_generation, last_token = self._last_host
            if ((token == last_token and layer.generation != last_generation)
                    or (token != last_token and layer.generation <= last_generation)):
                return None
        self._last_host = layer.generation, token
        return GameStream(GAME_APP_ID, self._worker.pid, self._process.boot, self._process.pid,
                          self._process.start, before.focus.xid, layer.generation, layer.generation)
