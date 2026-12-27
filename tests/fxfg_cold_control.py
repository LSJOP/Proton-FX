"""Bound ABI query without a game or VM. Uses an actual, pinned Apple Silicon executor."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time


def verify(host, vendor):
    lock = json.loads((Path(__file__).resolve().parents[1] / "manifests/fxfg-release.json").read_bytes())
    for path, digest in [(host, lock["pins"]["libwmtr_host.dylib"]), (vendor, lock["officialWMTRSHA256"])]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("unbound cold-control input")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        status = root / "status.json"
        os.environ.update(PROTON_FX_FXFG_CONTROL=str(root), PROTON_FX_FXFG_BOUND_SESSION="1",
                          PROTON_FX_FXFG_VENDOR=str(vendor.resolve()), PROTON_FX_FXFG_BOOTSTRAP="1")
        lib = ctypes.CDLL(str(host.resolve()))
        query = lib.wmtr_host_abi_version
        query.restype = ctypes.c_uint32
        assert not status.exists() and query() == 1
        nonce = previous = None
        until = time.monotonic() + 8
        while time.monotonic() < until:
            if status.exists():
                row = json.loads(status.read_bytes())
                assert row["worker_pid"] == os.getpid() and row["worker_nonce"]
                assert row["vendor_dispatch_abi"] == 1 and row["vendor_dispatch_slots"] == 147
                assert not any(row[k] for k in ("active", "requested", "target_admitted", "wmtr_ring_observed",
                                                "image_presented_in_interval", "image_generated_presentations"))
                if nonce:
                    assert nonce == row["worker_nonce"]
                    if previous < row["updated_at"]:
                        print("Real dispatch verified, stable worker nonce, no ring, no target, no display claim")
                        return
                else:
                    nonce, previous = row["worker_nonce"], row["updated_at"]
                    assert query() == 1
            time.sleep(.025)
        raise TimeoutError("cold control did not publish fresh status")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
