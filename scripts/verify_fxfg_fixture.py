#!/usr/bin/env python3
"""Validate positive timestamps from one controlled FX native-layer stream."""
import argparse
import json
import math
import re
import sys

ROW = re.compile(r"FXFG_RECEIPT (fixture-[0-9]+-(30|60)-[0-9]+),([0-9]+),(real|generated),([^,\s]+)$")


def verify(lines, requested_rate, stream=None, warmup=4, tail=4):
    if not (0 <= warmup <= 120 and 0 <= tail <= 120):
        raise ValueError("invalid warmup or tail trim")
    lanes = {}
    for line in lines:
        line = line.rstrip()
        if "FXFG_RECEIPT " not in line:
            continue
        match = ROW.search(line)
        if match is None:
            raise ValueError("malformed fixture receipt")
        lane, rate, frame, kind, value = match.groups()
        if int(rate) != requested_rate or (stream is not None and stream != lane):
            continue
        frames = lanes.setdefault(lane, {"real": {}, "generated": {}})[kind]
        serial = int(frame)
        if serial in frames:
            raise ValueError(f"duplicate {kind} receipt for {lane}/{serial}")
        frames[serial] = float(value)
    if len(lanes) != 1:
        raise ValueError(f"select one explicit fixture lane with --stream: {', '.join(lanes)}")
    lane, tracks = next(iter(lanes.items()))
    originals = sorted(tracks["real"])[warmup : -tail or None]
    if len(originals) < requested_rate + 1:
        raise ValueError("need at least one second of complete original frame intervals")
    left, right = originals[0], originals[-1]
    if len(originals) != right-left+1 or any(n not in tracks["generated"] for n in originals[1:]):
        raise ValueError("missing original or generated frame inside the measurement window")
    real = [tracks["real"][i] for i in originals]
    generated = [tracks["generated"][i] for i in originals[1:]]
    if any(t <= 0 or not math.isfinite(t) for t in real + generated):
        raise ValueError("zero or non-finite presentedTime")
    dt = 1.0 / requested_rate
    error = []
    for n, a, mid, b in zip(originals[1:], real, generated, real[1:]):
        if not (a < mid < b and .7*dt <= b-a <= 1.3*dt):
            raise ValueError(f"invalid ordering or cadence at frame {n}")
        error.append(abs(mid - (a+(b-a)*.5)))
        if error[-1] > .2*dt:
            raise ValueError(f"generated frame too far from midpoint at frame {n}")
    span = real[-1]-real[0]
    rates = {
        "original_fps": (len(real)-1)/span,
        "generated_fps": (len(generated)-1)/(generated[-1]-generated[0]),
        "displayed_fps": (len(real)+len(generated)-1)/span,
    }
    if any(abs(value-goal) > .05*goal for value, goal in zip(rates.values(), (requested_rate, requested_rate, 2*requested_rate))):
        raise ValueError(f"callback rates outside 5% of target: {rates}")
    return {"evidence": "controlled_native_fx_layer", "game_validated": False, "stream": lane,
            "original_callbacks": len(real), "generated_callbacks": len(generated),
            "max_midpoint_error_ms": 1000*max(error), **rates}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=argparse.FileType("r", encoding="utf-8"))
    p.add_argument("--rate", required=True, type=int, choices=(30,60))
    p.add_argument("--stream")
    p.add_argument("--warmup", type=int, default=4)
    p.add_argument("--tail", type=int, default=4)
    a = p.parse_args()
    try:
        print(json.dumps(verify(a.log,a.rate,a.stream,a.warmup,a.tail), indent=2, allow_nan=False))
        return 0
    except ValueError as err:
        print(f"FXFG fixture validation failed: {err}",file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
