#!/usr/bin/env python3
"""Render review and CSV from a version-1 JSON/JSONL FX benchmark record."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

FIELDS = (
    ("original_fps", "Original average FPS", "FPS"),
    ("presented_fps", "Actual presented FPS", "FPS"),
    ("median_fps", "Median FPS", "FPS"),
    ("minimum_fps", "Minimum FPS", "FPS"),
    ("maximum_fps", "Maximum FPS", "FPS"),
    ("one_percent_low", "1% Low", "FPS"),
    ("mean_frame_ms", "Mean frame time", "ms"),
    ("p99_frame_ms", "P99 frame time", "ms"),
    ("longest_frame_ms", "Longest frame time", "ms"),
    ("stutters_gt_50", "Stutters >50 ms", "count"),
    ("stutters_gt_150", "Stutters >150 ms", "count"),
    ("stutters_gt_50_per_min", "Stutters >50 ms per minute", "count/min"),
    ("stutters_gt_150_per_min", "Stutters >150 ms per minute", "count/min"),
    ("cpu_mean", "CPU mean", "%"), ("gpu_mean", "GPU mean", "%"),
    ("host_peak_gib", "Host peak memory", "GiB"),
    ("guest_peak_gib", "Guest peak memory", "GiB"),
    ("swap_delta_gib", "Swap delta", "GiB"), ("valid_seconds", "Valid duration", "s"),
)
METAL = (
    ("rendered_fps", "GPU-rendered FPS", "FPS"),
    ("original_presented_fps", "Original presented FPS", "FPS"),
    ("generated_presented_fps", "Generated presented FPS", "FPS"),
    ("dedup_presented_fps", "Deduplicated actual presented FPS", "FPS"),
    ("presentation_uplift_pct", "Presentation uplift", "%"),
    ("original_change_pct", "Original FPS change", "%"),
    ("original_presented_count", "Original presented frames", "count"),
    ("generated_presented_count", "Generated presented frames", "count"),
    ("actual_multiplier", "Achieved presentation multiplier", "×"),
    ("generation_compute_ms", "Generation compute time", "ms"),
    ("fallback_count", "Fallbacks", "count"),
    ("gpu_delta_pct", "Additional GPU utilization", "percentage points"),
    ("host_delta_gib", "Host memory delta", "GiB"),
    ("valid_seconds", "Valid duration", "s"),
)
COMPAT = ("steam_launch", "eac", "bridge", "movement", "camera", "menus",
          "scene_change", "rendering", "audio", "stability", "normal_exit", "fallback")
STATES = {"passed", "partial", "failed", "blocked", "not tested", "not applicable"}
MATCH_KEYS = (
    "hardware", "macos", "fx_build", "steamos", "game_build", "api",
    "game_resolution", "display_resolution", "refresh_hz", "quality",
    "vm_cpu", "vm_memory_gib", "fps_cap", "window", "scene", "route",
    "warmup_protocol", "launcher_state", "metalfx",
)


def load(path):
    raw = path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = [json.loads(line) for line in raw.splitlines() if line.strip()]
    return data if isinstance(data, list) else [data]


def metric(record, group, name):
    entry = record.get(group, {}).get(name)
    if entry is None:
        return (None, "", "", "", "")
    n = entry["value"]
    metadata = tuple(entry.get(k, "") for k in ("source", "definition", "window", "evidence"))
    if type(n) not in (int, float) or not math.isfinite(n) or not all(
        isinstance(item, str) and item.strip() for item in metadata
    ):
        raise ValueError(f"{name}: expected finite value with source, definition, window and evidence")
    return (n, *metadata)


def compatibility(record, name):
    entry = record.get("compatibility", {}).get(name)
    if entry is None:
        return "not tested", ""
    if entry.get("status") not in STATES or not str(entry.get("evidence", "")).strip():
        raise ValueError(f"{name}: expected known compatibility status and evidence or reason")
    return entry["status"], entry["evidence"]


def grouped(records):
    if not records or len(records) > 2:
        raise ValueError("give one trial or two trials in reference/comparison order")
    for row in records:
        if row.get("schema") != 1 or not row.get("id") or not row.get("started_at"):
            raise ValueError("expected schema 1, id and started_at")
        for group, fields in (("performance", FIELDS), ("metalfx", METAL)):
            for field, _, _ in fields:
                metric(row, group, field)
        for key in COMPAT:
            compatibility(row, key)
    if len({row["id"] for row in records}) != len(records):
        raise ValueError("trial IDs must differ")
    return records


def matching(records):
    if len(records) != 2:
        return False
    a, b = records
    ae, be = (row.get("comparison_conditions", {}) for row in records)
    keys = MATCH_KEYS
    # Only a declared, same-stack FXFG experiment may vary MetalFX.
    if a.get("comparison_axis") == b.get("comparison_axis") == "metalfx":
        if (ae.get("metalfx"), be.get("metalfx")) != ("OFF", "ON"):
            return False
        if not ae.get("runtime_stack") or ae["runtime_stack"] != be.get("runtime_stack"):
            return False
        keys = tuple(k for k in MATCH_KEYS if k != "metalfx")
    return (
        all(k in ae and k in be and ae[k] is not None and ae[k] != "" and ae[k] == be[k]
            for k in keys)
        and a.get("valid") is True and b.get("valid") is True
        and metric(a, "performance", "valid_seconds")[0] is not None
        and metric(a, "performance", "valid_seconds")[0] == metric(b, "performance", "valid_seconds")[0]
    )


def fmt(x):
    return "N/A" if x is None else f"{x:.4f}".rstrip("0").rstrip(".")


def md(text):
    return str(text).replace("|", "&#124;").replace("\n", " ").replace("\r", "")


def markdown(records, out):
    comparable = matching(records)
    print("# FX evidence comparison", file=out)
    if len(records) == 2 and not comparable:
        print("\nConditions or valid durations are not matched. No deltas are calculated.", file=out)
    for group, fields in (("performance", FIELDS), ("metalfx", METAL)):
        if group == "metalfx" and not any(row.get(group) for row in records):
            continue
        print(f"\n## {group}\n", file=out)
        print("| Metric | " + " | ".join(md(row["id"]) for row in records) + " | B − A | B vs A |", file=out)
        print("|" + " --- |" * (len(records) + 3), file=out)
        for key, label, unit in fields:
            values = [metric(row, group, key) for row in records]
            delta = rel = None
            if comparable and all(v[0] is not None for v in values) and values[0][1:4] == values[1][1:4]:
                a, b = (v[0] for v in values)
                delta = b - a
                rel = 100 * delta / a if a else None
            cells = [f"{label} ({unit})"]
            cells.extend(fmt(v[0]) + (f" ({md(v[4])})" if v[4] else "") for v in values)
            cells.extend((fmt(delta), fmt(rel) + "%" if rel is not None else "N/A"))
            print("| " + " | ".join(cells) + " |", file=out)
    print("\n## Compatibility\n", file=out)
    print("| Check | " + " | ".join(md(row["id"]) for row in records) + " |", file=out)
    print("|" + " --- |" * (len(records) + 1), file=out)
    for key in COMPAT:
        vals = [compatibility(row, key) for row in records]
        print("| " + " | ".join([key, *(md(s) + (f" ({md(e)})" if e else "") for s, e in vals)]) + " |", file=out)


def as_csv(records, out):
    w = csv.writer(out, lineterminator="\n")
    w.writerow(("trial", "started_at", "group", "key", "value", "unit", "source",
                "definition", "window", "evidence"))
    for row in records:
        prefix = (row["id"], row["started_at"])
        for group, fields in (("performance", FIELDS), ("metalfx", METAL)):
            if group == "metalfx" and not row.get(group):
                continue
            for key, _, unit in fields:
                value, *provenance = metric(row, group, key)
                w.writerow((*prefix, group, key, "N/A" if value is None else value, unit, *provenance))
        for key in COMPAT:
            state, evidence = compatibility(row, key)
            w.writerow((*prefix, "compatibility", key, state, "", "", "", "", evidence))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--format", choices=("markdown", "csv", "json", "jsonl"), required=True)
    args = p.parse_args()
    try:
        records = grouped(load(args.input))
        if args.format == "markdown":
            markdown(records, sys.stdout)
        elif args.format == "csv":
            as_csv(records, sys.stdout)
        elif args.format == "json":
            print(json.dumps(records, ensure_ascii=False, allow_nan=False, indent=2))
        else:
            for row in records:
                print(json.dumps(row, ensure_ascii=False, allow_nan=False))
    except (KeyError, ValueError, TypeError) as error:
        p.exit(2, f"Invalid benchmark input: {error}\n")


if __name__ == "__main__":
    main()
