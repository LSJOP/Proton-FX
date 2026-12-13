"""Extract same-thread Wine SEH evidence from a single private Proton log."""
import json
import re
import sys

LINE = re.compile(r"^(\d+\.\d+):([0-9a-f]+:[0-9a-f]+):\w+:seh:(.*)$", re.I)


def analyze(lines):
    pending, errors = {}, []
    for line in lines:
        match = LINE.match(line)
        if not match:
            continue
        at, thread, message = match.groups()
        if message.startswith("dispatch_exception code="):
            pending.pop(thread, None)
            if "code=c0000005 " in message.lower():
                pending[thread] = dict(time=float(at), parameters={}, stack=[])
        av = pending.get(thread)
        if av is not None:
            info = re.search(r"dispatch_exception +info\[(\d+)\]=([0-9a-f]+)", message, re.I)
            if info:
                av["parameters"][info[1]] = hex(int(info[2], 16))
            if "virtual_unwind backtrace: " in message:
                av["stack"].append(message.split("backtrace: ", 1)[1].strip())
        if "Unhandled exception code " in message:
            error = dict(time=float(at), thread=thread, exception=message.strip())
            if av and 0 <= float(at) - av["time"] <= 2:
                error["preceding_av"] = av
            pending.pop(thread, None)
            errors.append(error)
    # The Steam wrapper can return zero even after a crash.
    return {"normal_exit": "failed" if errors else "unverified", "unhandled": errors}


if __name__ == "__main__":
    print(json.dumps(analyze(sys.stdin), indent=2))
