#!/usr/bin/env python3
"""Read the Linux/AArch64 memory-model ABI and test TSO in a fresh thread."""

import ctypes
import json
import platform
import threading

PR_GET_MEM_MODEL = 0x6D4D444C
PR_SET_MEM_MODEL = 0x4D4D444C
MEM_MODEL_TSO = 1


def main():
    if (platform.system(), platform.machine()) != ("Linux", "aarch64"):
        raise SystemExit("Run this probe in the AArch64 Linux Guest")

    prctl = ctypes.CDLL(None, use_errno=True).prctl
    prctl.argtypes = [ctypes.c_int, *([ctypes.c_ulong] * 4)]
    prctl.restype = ctypes.c_int

    def call(option, value=0):
        ctypes.set_errno(0)
        result = prctl(option, value, 0, 0, 0)
        return {"result": result, "errno": ctypes.get_errno() if result == -1 else 0}

    receipt = {"kernel": platform.release(), "initial": call(PR_GET_MEM_MODEL)}

    def probe():
        # Only the worker changes its own memory model.
        receipt["set_tso"] = call(PR_SET_MEM_MODEL, MEM_MODEL_TSO)
        receipt["worker"] = call(PR_GET_MEM_MODEL)
        child = threading.Thread(
            target=lambda: receipt.update(inherited=call(PR_GET_MEM_MODEL))
        )
        child.start()
        child.join()

    thread = threading.Thread(target=probe)
    thread.start()
    thread.join()
    receipt["caller_after"] = call(PR_GET_MEM_MODEL)
    print(json.dumps(receipt, indent=2))
    return 1 if receipt["caller_after"] != receipt["initial"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
