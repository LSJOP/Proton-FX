"""Optional, one-dispatch FXFG broker owned by the Steam Compatible entry point."""
import os
from pathlib import Path, PurePosixPath
import re
import select
import subprocess
import time

from compatible_profile import HD2, HD2_ENTRY_POINTS
from fxfg_guest_focus import _process, read_scoped_focus
from fxfg_guest_launch import prepare_launch
from fxfg_guest_seqpacket import Receiver, Refused


def _eligible(args, env):
    ids = {env[name] for name in ("SteamAppId", "STEAM_COMPAT_APP_ID") if env.get(name)}
    return (ids == {HD2} and len(args) > 1 and args[0] in {"run", "waitforexitandrun"}
            and PurePosixPath(args[1].replace("\\", "/")).name.lower() in HD2_ENTRY_POINTS
            and "--use-d3d11" in args[2:] and not any(
                arg.lower() in {"--use-d3d12", "--use-vulkan"} for arg in args[2:]))


def _environment(data, session, resources, env):
    uid = os.geteuid()
    mapping = data / "pfx/dosdevices/z:"
    scope = Path("/run/user") / str(uid) / ("fxfg-window-v1." + resources.token)
    if (not uid or resources.broker_pid != os.getpid()
            or not re.fullmatch("[0-9a-f]{32}", resources.token)
            or session.drive != "Z" or not mapping.is_symlink()
            or mapping.parent.resolve(strict=True) != mapping.parent
            or mapping.resolve(strict=True) != Path("/")
            or resources.companion_directory != scope / "companion"):
        raise Refused("Guest companion path mismatch")
    # The Steam Runtime is constructed here, after Steam has already started.
    # Share only this private socket/companion scope with its container.
    mounts = env.get("PRESSURE_VESSEL_FILESYSTEMS_RW", "")
    return dict(env, PRESSURE_VESSEL_FILESYSTEMS_RW=os.pathsep.join(filter(None, (mounts, str(scope)))),
                FXFG_WINDOW_DOS_DRIVE_V1=session.drive, FXFG_WINDOW_UID_V1=str(uid),
                FXFG_WINDOW_SESSION_V1=resources.token, FXFG_WINDOW_BROKER_PID_V1=str(resources.broker_pid))


def _identity(focus):
    return focus.boot, focus.linux_pid, focus.linux_start


def _watch(child, session, resources):
    receiver = None
    current = identity = None
    verified = False
    retired = set()
    try:
        while child.poll() is None:
            if session.current_binding() != session.binding:
                raise Refused("Guest binding lost")
            if receiver is None and not select.select([resources.listener], [], [], .30)[0]:
                continue
            try:
                focus = read_scoped_focus()
            except (ValueError, OSError, subprocess.SubprocessError):
                focus = None
            if receiver is None and focus is not None:
                pid, start = focus.linux_pid, focus.linux_start
                identity = _identity(focus)
                receiver = Receiver(resources.listener, pid=pid, uid=os.geteuid(),
                                    incarnation=lambda: _process(pid)[0] == start)
            # Drain pending detach/attach events before publishing a fresh sample.
            while receiver is not None:
                event = receiver.receive()
                if event is None:
                    break
                token = (event.hwnd, event.view, event.layer)
                if event.kind == 72:
                    if current is not None or token in retired:
                        raise Refused("ambiguous or reused attachment")
                    current = event
                    verified = False
                else:
                    if current is None or (current.hwnd, current.view, current.layer, current.xid) != (*token, event.xid):
                        raise Refused("foreign detach")
                    retired.add(token)
                    current = None
            if current is not None and focus is not None and _identity(focus) == identity and current.xid == focus.xid:
                # The Unix driver may not yet be mapped at first presentation.
                if not verified:
                    verified = session.verify_loaded(pid, resources.companion_directory)
                    if verified:
                        continue  # resample focus and drain events after hashing
                if verified:
                    session.publish(current, focus)
                else:
                    session.publish(None, None)
            else:
                session.publish(None, None)
            time.sleep(.30)
    finally:
        if receiver is not None:
            receiver.close()
        session.publish(None, None)


def run_if_claimed(root, data, runtime, args, env):
    """Return None only before dispatch. Never retry a started Steam game."""
    if not _eligible(args, env):
        return None
    child = None
    code = None
    try:
        from fxfg_guest_deploy import claim

        with claim(root, data) as session:
            if session is None:
                return None
            with prepare_launch(session.binding, session.current_binding, session.pair) as resources:
                child_env = _environment(data, session, resources, env)
                child = subprocess.Popen([str(runtime), f"--verb={args[0]}", "--",
                                          str(session.proton), *args], env=child_env)
                try:
                    _watch(child, session, resources)
                finally:
                    # Even if proof is lost, retain the pair and tool while the
                    # game is running. Only the optional observation stops.
                    code = child.wait()
    except Exception:
        # Deployment/observation is optional. Do not propagate Guest metadata
        # or credentials to Steam logs, or dispatch a second copy on teardown.
        if child is None:
            return None
    if child is None:
        return None
    if code is None:
        code = child.wait()
    return code if code >= 0 else 128 - code
