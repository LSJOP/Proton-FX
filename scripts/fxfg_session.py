"""Join qualified game presentation evidence and publish one exit-time record.

The caller must prove the identity in the active FX/Guest session; this module
does not infer a relation from focus, texture size, a process name or VM uptime.
An unsupported identity source leaves every FPS field unknown.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import time

from fxfg_baseline import BaselineGate

GAME_APP_ID = 553850
FIELDS = ("original_render_fps", "original_presented_fps",
          "generated_presented_fps", "final_presented_fps")
ORIGIN = {"original_render_fps": "bound_wmtr_source_render_completed",
          "original_presented_fps": "bound_cametallayer_positive_presented_time",
          "generated_presented_fps": "bound_cametallayer_positive_presented_time",
          "final_presented_fps": "bound_cametallayer_positive_presented_time"}


def positive_integer(value):
    return type(value) is int and value > 0


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class GameStream:
    app_id: int
    worker_pid: int
    guest_boot: str
    guest_pid: int
    guest_pid_start: int
    focused_xid: int
    layer_stream: int
    layer_generation: int

    def session_id(self):
        # Opaque to the launcher: never export the guest boot, PID, XID or layer.
        data = json.dumps(tuple(vars(self).values()), ensure_ascii=True, separators=(",", ":"))
        return hashlib.sha256(data.encode("ascii")).hexdigest()

    def valid(self):
        return (self.app_id == GAME_APP_ID and isinstance(self.guest_boot, str)
                and bool(self.guest_boot)
                and all(positive_integer(value) for value in (
                    self.worker_pid, self.guest_pid, self.guest_pid_start,
                    self.focused_xid, self.layer_stream, self.layer_generation)))


@dataclass(frozen=True)
class EvidenceWindow:
    identity: GameStream
    start: float
    end: float
    # This is a qualified window rather than an estimate from event count alone.
    # Unknown/mixed focus or generation settings must split/close the window.
    bound: bool
    foreground: bool
    visible: bool
    requested: bool
    render_complete: bool
    presentation_complete: bool

    def valid(self):
        return (isinstance(self.identity, GameStream) and self.identity.valid()
                and finite(self.start) and finite(self.end)
                and 0 < self.start < self.end and 1 <= self.end - self.start <= 2
                and self.bound is True and self.foreground is True and self.visible is True
                and type(self.requested) is bool)


@dataclass(frozen=True)
class Feedback:
    identity: GameStream
    frame: int
    kind: str
    time: float


class GameSession:
    def __init__(self):
        self.gate = BaselineGate()
        self.identity = None
        self.totals = dict.fromkeys(FIELDS, 0.0)
        self.durations = dict.fromkeys(FIELDS, 0.0)
        self.minimum = self.maximum = None
        self.requests = set()
        self.had_generation = False
        self.end = None
        self.invalid = False

    def ingest(self, window, samples, *, off_lower_bound=False):
        unknown = dict.fromkeys(FIELDS)
        if not isinstance(window, EvidenceWindow) or not window.valid():
            self.gate = BaselineGate()
            return unknown, False
        if self.identity is None:
            self.identity = window.identity
        if self.identity != window.identity or (self.end is not None and window.start < self.end):
            self.gate = BaselineGate()
            self.invalid = True
        if self.invalid:
            return unknown, False
        self.end = window.end
        seen = {"render": set(), "real": set(), "generated": set()}
        ambiguous = set()
        for sample in samples:
            if (not isinstance(sample, Feedback) or sample.identity != window.identity
                    or not positive_integer(sample.frame) or sample.kind not in seen
                    or not finite(sample.time) or not window.start <= sample.time < window.end):
                continue
            if sample.frame in seen[sample.kind]:
                ambiguous.add(sample.kind)
            seen[sample.kind].add(sample.frame)
        rates = unknown.copy()
        elapsed = window.end - window.start
        if window.render_complete is True and "render" not in ambiguous and seen["render"]:
            rates["original_render_fps"] = len(seen["render"]) / elapsed
        if (window.presentation_complete is True and not {"real", "generated"} & ambiguous
                and seen["real"] and (window.requested or not seen["generated"])):
            rates["original_presented_fps"] = len(seen["real"]) / elapsed
            rates["generated_presented_fps"] = len(seen["generated"]) / elapsed
            rates["final_presented_fps"] = (len(seen["real"]) + len(seen["generated"])) / elapsed
        gate_render, gate_present = rates["original_render_fps"], rates["original_presented_fps"]
        if off_lower_bound and not window.requested and not ambiguous and not seen["generated"]:
            # Conservative admission evidence, not complete performance statistics.
            # Count only unique positive callbacks observed inside this window.
            gate_render, gate_present = len(seen["render"]) / elapsed, len(seen["real"]) / elapsed
        baseline = self.gate.observe(now=window.end, stream=window.identity,
            game_bound=True, visible=True, foreground=True, requested=window.requested,
            render_fps=gate_render, presented_fps=gate_present)
        for field, rate in rates.items():
            if rate is not None:
                self.totals[field] += rate * elapsed
                self.durations[field] += elapsed
        final = rates["final_presented_fps"]
        if final is not None:
            self.requests.add(window.requested)
            self.minimum = final if self.minimum is None else min(self.minimum, final)
            self.maximum = final if self.maximum is None else max(self.maximum, final)
            self.had_generation |= rates["generated_presented_fps"] > 0
        return rates, baseline

    def summary(self, exited_identity):
        # A different process (including PID recycling) cannot finalize this run.
        if (self.invalid or self.identity is None or self.identity != exited_identity
                or self.minimum is None):
            return None
        rates = {field: self.totals[field] / self.durations[field] if self.durations[field] else None
                 for field in FIELDS}
        return {"schema": 1, "app_id": GAME_APP_ID, "valid": True, "fps_scope": "verified_game_stream",
                "session_id": self.identity.session_id(), "exited_at": time.time(),
                "average_fps": rates["final_presented_fps"], "minimum_fps": self.minimum,
                "maximum_fps": self.maximum, "valid_presented_seconds": self.durations["final_presented_fps"],
                "frame_generation_requested": next(iter(self.requests)) if len(self.requests) == 1 else None,
                "frame_generation_active": self.had_generation,
                "metric_sources": {key: ORIGIN[key] for key in FIELDS if rates[key] is not None}, **rates}


def publish_last_game(control_directory, summary):
    """Preserve the previous record on an invalid exit; no launcher-side polling."""
    if summary is None:
        return False
    root = Path(control_directory)
    directory = root.stat()
    if root.resolve() != root or not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.getuid() or directory.st_mode & 0o077:
        raise ValueError("FXFG requires the existing private control directory")
    with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as temporary:
        pending = Path(temporary.name)
        try:
            json.dump(summary, temporary, sort_keys=True, allow_nan=False)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary.close()
            if (root / "last-game.json").is_symlink():
                raise ValueError("refusing a symlinked last-game record")
            os.replace(pending, root / "last-game.json")
        finally:
            pending.unlink(missing_ok=True)
    return True
