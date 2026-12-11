"""Bind the official FX normal-exit entry to an exact owned Guest process.

This module does not read frame statistics from the official FX report.
The caller must independently own/fence the actual worker and provide
authenticated before/after Guest process evidence and new FX session rows.
"""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from fxfg_session import GameStream, finite
from fxfg_session_transport import GuestExit


@dataclass(frozen=True)
class ExitObservation:
    boot: str
    pid: int
    start: int
    monotonic: float
    wall: float
    state: str


def _sid(value):
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        return str(UUID(value))
    except ValueError:
        return None


def attest_owned_exit(*, stream, departure, verified_worker_pid, previous_sids,
                      rows, last_seen_monotonic, last_seen_wall):
    """Return a normal GuestExit only for new official end + exact PID disappearance."""
    if (not isinstance(stream, GameStream) or not stream.valid()
            or type(verified_worker_pid) is not int or verified_worker_pid != stream.worker_pid
            or not isinstance(departure, ExitObservation) or departure.state != "gone"
            or (departure.boot, departure.pid, departure.start) !=
               (stream.guest_boot, stream.guest_pid, stream.guest_pid_start)
            or not all(finite(k) for k in (departure.monotonic, departure.wall,
                                           last_seen_monotonic, last_seen_wall))
            or not isinstance(previous_sids, (set, frozenset, list, tuple)) or len(previous_sids) > 64
            or not isinstance(rows, (list, tuple)) or len(rows) > 64):
        return None
    elapsed, elapsed_wall = departure.monotonic - last_seen_monotonic, departure.wall - last_seen_wall
    if not 0 < elapsed <= 12 or not 0 < elapsed_wall <= 13 or abs(elapsed - elapsed_wall) > 1:
        return None
    older = {_sid(k) for k in previous_sids}
    if None in older:
        return None
    candidates = []
    for row in rows:
        if type(row) is not dict or type(row.get("report")) is not dict:
            continue
        report = row["report"]
        sid = _sid(report.get("sid"))
        if sid is None or sid in older or type(report.get("appid")) is not int or report["appid"] != stream.app_id:
            continue
        if not isinstance(row.get("ended"), str) or len(row["ended"]) > 40:
            return None
        try:
            ended = datetime.fromisoformat(row["ended"].replace("Z", "+00:00"))
            if ended.tzinfo is None:
                return None
            when = ended.timestamp()
        except (ValueError, OSError, OverflowError):
            return None
        if last_seen_wall - 1 <= when <= departure.wall + 1:
            candidates.append(report)
    if (len(candidates) != 1 or candidates[0].get("end") != "exit"
            or candidates[0].get("gfx") != "dxmt" or candidates[0].get("launched") is not True
            or type(candidates[0].get("v")) is not int or candidates[0]["v"] != 2):
        return None
    return GuestExit(departure.boot, departure.pid, departure.start, "exit", departure.monotonic)
