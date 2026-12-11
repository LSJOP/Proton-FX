#!/usr/bin/env python3
"""Offline reducer for a bounded, private VirtIO GPU tracefs snapshot.

Scope --task to Linux Guest TIDs independently verified for the same boot,
process/thread lifetimes and capture interval. Pair responses by device,
queue and kernel sequence, never by the response worker's TID. Use a shared
Guest trace clock for cross-CPU ordering. A response is a transport witness,
not a DXMT Present, Metal completion, display receipt or root cause.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

SUBMIT_3D = 0x0207
OK_NODATA = 0x1100
MAX_BYTES = 16 * 1024 * 1024
_RECORD = re.compile(
    r"^\s*.+-(?P<tid>[0-9]{1,10})\s+(?:\(\s*\S+\s*\)\s+)?"
    r"\[[0-9]+\]\s+\S+\s+(?P<whole>[0-9]{1,12})\.(?P<frac>[0-9]{1,9}):\s+"
    r"virtio_gpu_cmd_(?P<side>queue|response):\s+vdev=(?P<dev>[0-9]{1,10})"
    r"\s+vq=(?P<vq>[0-9]{1,10})\s+name=\S+\s+type=0x(?P<type>[0-9a-fA-F]{1,8})"
    r"\s+flags=0x[0-9a-fA-F]{1,8}\s+fence_id=[0-9]{1,20}\s+ctx_id=[0-9]{1,10}"
    r"\s+num_free=[0-9]{1,10}\s+seqno=(?P<seq>[0-9]{1,10})\s*$"
)
_HEADER = re.compile(r"entries-in-buffer/entries-written:\s*([0-9]+)/([0-9]+)")


def summarize(lines, tids):
    if not tids or any(type(tid) is not int or not 0 < tid < 2**31 for tid in tids):
        raise ValueError("verified Linux task IDs required")
    requests, responses = defaultdict(list), defaultdict(list)
    warnings = set()
    size = 0
    for line in lines:
        size += len(line.encode("utf-8"))
        if size > MAX_BYTES or len(line) > 4096:
            raise ValueError("trace exceeds offline capture budget")
        if "LOST" in line and "EVENTS" in line:
            warnings.add("lost_records")
        hdr = _HEADER.search(line)
        if hdr and int(hdr[1]) != int(hdr[2]):
            warnings.add("ring_wrapped_or_partially_consumed")
        if "virtio_gpu_cmd_queue:" not in line and "virtio_gpu_cmd_response:" not in line:
            continue
        row = _RECORD.fullmatch(line)
        if row is None:
            warnings.add("unsupported_event")
            continue
        key = tuple(int(row[field]) for field in ("dev", "vq", "seq"))
        if any(value >= 2**32 for value in key):
            warnings.add("unsupported_event")
            continue
        ns = int(row["whole"]) * 10**9 + int(row["frac"].ljust(9, "0"))
        kind = int(row["type"], 16)
        if row["side"] == "queue":
            requests[key].append((ns, int(row["tid"]) in tids and kind == SUBMIT_3D))
        else:
            responses[key].append((ns, kind))
    owned = [ns for entries in requests.values() for ns, known in entries if known]
    matched, outstanding, ambiguous = [], 0, 0
    for key, entries in requests.items():
        submits = [ns for ns, known in entries if known]
        if not submits:
            continue
        incoming = responses.get(key, ())
        if len(entries) != 1 or len(incoming) > 1:
            ambiguous += 1
        elif not incoming or incoming[0][0] < submits[0]:
            outstanding += 1
        else:
            matched.append(incoming[0])
    return {
        "schema": 1,
        "scope": "observed_guest_virtio_submits_only",
        "owned_submits": len(owned),
        "matched_responses": len(matched),
        "ok_nodata_responses": sum(kind == OK_NODATA for _, kind in matched),
        "without_observed_response": outstanding,
        "ambiguous_owned_keys": ambiguous,
        "last_owned_submit_ns": max(owned, default=None),
        "last_matched_response_ns": max((ns for ns, _ in matched), default=None),
        "warnings": sorted(warnings),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--task", type=int, action="append", required=True,
                        help="independently verified Guest TID; repeat per task")
    args = parser.parse_args()
    if not args.trace.is_file() or args.trace.stat().st_size > MAX_BYTES:
        parser.error("expected a bounded regular trace file")
    try:
        with args.trace.open(encoding="utf-8") as trace:
            result = summarize(trace, set(args.task))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
