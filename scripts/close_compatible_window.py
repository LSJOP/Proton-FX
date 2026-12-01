"""Request an ordinary window close for HELLDIVERS 2 in the bound DEV Guest."""

import argparse
import ctypes as c
import os
from pathlib import Path
import platform
import re
import subprocess


class ClientMessage(c.Structure):
    _fields_ = [
        ("type", c.c_int),
        ("serial", c.c_ulong),
        ("send_event", c.c_int),
        ("display", c.c_void_p),
        ("window", c.c_ulong),
        ("message_type", c.c_ulong),
        ("format", c.c_int),
        ("data", c.c_long * 5),
    ]


def find_game_window():
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True, timeout=5)
    windows = re.findall(
        r'^\s*(0x[\da-f]+)\s+"HELLDIVERS(?:™)? 2": '
        r'\("steam_app_553850" "steam_app_553850"\)',
        tree,
        re.MULTILINE,
    )
    if len(windows) != 1:
        raise ValueError("Expected one HELLDIVERS 2 window on the selected X display")
    protocols = subprocess.check_output(
        ["xprop", "-id", windows[0], "WM_PROTOCOLS"], text=True, timeout=5
    )
    if not re.search(r"\bWM_DELETE_WINDOW\b", protocols):
        raise ValueError("The game window does not advertise WM_DELETE_WINDOW")
    return int(windows[0], 16)


def request_close(window):
    x11 = c.CDLL("libX11.so.6")
    x11.XOpenDisplay.argtypes = [c.c_char_p]
    x11.XOpenDisplay.restype = c.c_void_p
    x11.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
    x11.XInternAtom.restype = c.c_ulong
    x11.XSendEvent.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_long, c.c_void_p]
    x11.XSync.argtypes = [c.c_void_p, c.c_int]
    x11.XCloseDisplay.argtypes = [c.c_void_p]

    display = x11.XOpenDisplay(None)
    if not display:
        raise ValueError("Could not open the selected X display")
    try:
        protocols = x11.XInternAtom(display, b"WM_PROTOCOLS", True)
        delete_window = x11.XInternAtom(display, b"WM_DELETE_WINDOW", True)
        if not protocols or not delete_window:
            raise ValueError("The selected X display has no window close protocol")
        # XEvent is a union with storage for 24 longs on this ABI.
        buffer = (c.c_long * 24)()
        message = ClientMessage.from_buffer(buffer)
        message.type = 33  # ClientMessage
        message.display = display
        message.window = window
        message.message_type = protocols
        message.format = 32
        message.data[0] = delete_window
        if not x11.XSendEvent(display, window, False, 0, c.byref(buffer)):
            raise ValueError("X11 did not queue the close request")
        x11.XSync(display, False)
    finally:
        x11.XCloseDisplay(display)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot-id", required=True, help="boot ID from the bound DEV Guest")
    args = parser.parse_args()
    try:
        if (platform.system(), platform.machine()) != ("Linux", "aarch64") or os.geteuid() == 0:
            raise ValueError("Run as the ordinary user in the bound ARM64 DEV Guest")
        if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != args.boot_id:
            raise ValueError("Guest boot identity changed")
        request_close(find_game_window())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Compatible window close: {exc}\n")
    print("HELLDIVERS 2 window close requested")


if __name__ == "__main__":
    main()
