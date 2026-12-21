"""Summarize a contiguous, externally authenticated 1080p game receipt window.

The caller must first join the Guest witness to the worker and layer. These
measurements are diagnostic only and grant no runtime or release authority.
"""
from collections import Counter
import math
import statistics


def timing(times, start, seconds):
    times = sorted(set(times))
    if len(times) < 2:
        raise ValueError("insufficient presentations")
    bins = [0] * seconds
    for t in times:
        if not math.isfinite(t) or not start <= t < start + seconds:
            raise ValueError("out of window")
        bins[int(t - start)] += 1
    intervals = sorted(1000 * (b - a) for a, b in zip(times, times[1:]))
    count = len(intervals)
    return dict(presented_fps=len(times) / seconds, median_fps=1000 / statistics.median(intervals),
                minimum_fps=min(bins), maximum_fps=max(bins),
                one_percent_low=1000 / statistics.mean(intervals[-math.ceil(count / 100):]),
                mean_frame_ms=statistics.mean(intervals), p99_frame_ms=intervals[math.ceil(.99 * count) - 1],
                longest_frame_ms=max(intervals), stutters_gt_50=sum(x > 50 for x in intervals),
                stutters_gt_150=sum(x > 150 for x in intervals), valid_seconds=seconds)


def summarize(rows, start, seconds, enabled, identity):
    stop = start + seconds
    first = previous = None
    frames = {}
    for row in rows:
        batch = row["wmtr_session_receipts"]
        opened, closed = batch["opened_at"], batch["closed_at"]
        if closed < start or opened >= stop + .5:
            continue
        layer, = batch["layers"]
        key = (row["worker_pid"], row["worker_nonce"], layer["layer"], layer["session_attach_tag"])
        if (key != identity or not layer["foreground"] or not layer["visible"]
                or (layer["drawable_width"], layer["drawable_height"]) != (1920, 1080)
                or not row["target_admitted"] or (opened < stop and row["requested"] is not enabled)
                or batch["loss"] or not 0 < closed - opened < 1):
            raise ValueError("unqualified interval")
        if previous and (previous["sequence"] + 1 != batch["sequence"] or previous["closed_at"] != opened):
            raise ValueError("discontinuous receipts")
        first = first or batch
        previous = batch
        for event in batch["frames"]:
            role, frame, stamp = event["kind"], event["frame"], event["time"]
            if (event["layer"] != layer["layer"] or role not in ("real", "generated", "render")
                    or not math.isfinite(stamp) or stamp <= 0 or frame <= 0):
                raise ValueError("invalid receipt")
            if not start <= stamp < stop:
                continue
            if frames.setdefault((role, frame), stamp) != stamp:
                raise ValueError("conflicting receipt")
    if not first or first["opened_at"] > start or previous["closed_at"] < stop + .5:
        raise ValueError("missing coverage")
    counts = Counter(role for role, _ in frames)
    if not counts["real"] or not counts["render"] or (not enabled and counts["generated"]):
        raise ValueError("inconsistent frame roles")
    shown = {t for (role, _), t in frames.items() if role != "render"}
    return timing(shown, start, seconds), dict(
        rendered_fps=counts["render"] / seconds, original_presented_fps=counts["real"] / seconds,
        generated_presented_fps=counts["generated"] / seconds, dedup_presented_fps=len(shown) / seconds,
        original_presented_count=counts["real"], generated_presented_count=counts["generated"],
        actual_multiplier=len(shown) / counts["real"], valid_seconds=seconds)


def continuity(rows, start, seconds, enabled, identity):
    """Audit the same qualified interval as summarize, including silence at both edges.

    A render receipt means GPU completion. Absent receipts alone cannot identify
    the Guest, transport, generation or display stage responsible for a gap.
    """
    summarize(rows, start, seconds, enabled, identity)
    stop = start + seconds
    streams = {kind: {} for kind in ("render", "real", "generated")}
    duplicates = Counter()
    for row in rows:
        batch = row["wmtr_session_receipts"]
        if batch["closed_at"] < start or batch["opened_at"] >= stop + .5:
            continue
        for event in batch["frames"]:
            kind, frame, stamp = event["kind"], event["frame"], event["time"]
            if start <= stamp < stop:
                if frame in streams[kind]:
                    duplicates[kind] += 1
                streams[kind][frame] = stamp
    result = {}
    for kind, frames in streams.items():
        ordered = sorted((time, frame) for frame, time in frames.items())
        times = [start, *(time for time, _ in ordered), stop]
        result[kind] = dict(
            count=len(frames), repeated_receipts=duplicates[kind],
            nonmonotonic=sum(t >= u or i >= j for (t, i), (u, j) in zip(ordered, ordered[1:])),
            maximum_gap_ms=1000 * max(b-a for a, b in zip(times, times[1:])),
        )
    real = streams["real"]
    verified = outside = missing = 0
    for frame, stamp in streams["generated"].items():
        if frame not in real or frame-1 not in real:
            missing += 1  # Includes pairs crossing the selected interval boundary.
        elif real[frame-1] < stamp < real[frame]:
            verified += 1
        else:
            outside += 1
    result["midpoints"] = dict(verified=verified, outside=outside, missing_neighbor=missing)
    return result
