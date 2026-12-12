"""Compose the verified pair and the one-launch listener for the Guest broker.

No game dispatch or daemon is implemented here. The caller owns the authenticated
Host/Guest lease and the lifetime of the normal Steam launch it dispatches.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import secrets
import socket

from fxfg_guest_endpoint import launch_endpoint
from fxfg_guest_runtime_pair import VerifiedPairInput, stage_pair
from fxfg_guest_seqpacket import Refused


@dataclass(frozen=True)
class LaunchResources:
    listener: socket.socket
    token: str
    broker_pid: int
    companion_directory: Path


@contextmanager
def prepare_launch(expected_binding, current_binding, pair: VerifiedPairInput):
    """Prepare the launch resources only after revalidating the existing lease.

    The caller retains them through trusted game exit/fallback; do not close
    merely because the launcher GUI disappeared. current_binding must return
    independently verified boot, account, disk and FX worker identity.
    """
    if expected_binding is None or current_binding() != expected_binding:
        raise Refused("launch binding not established")
    token = secrets.token_hex(16)
    with launch_endpoint(token) as (listener, owned_scope):
        staged = stage_pair(owned_scope, pair)
        try:
            if current_binding() != expected_binding:
                raise Refused("launch binding changed before dispatch")
            yield LaunchResources(listener, token, os.getpid(), owned_scope / "companion")
        finally:
            staged.retire()
