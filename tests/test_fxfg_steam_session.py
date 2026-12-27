"""Steam adapter regression fixtures. No real Steam, Guest or FX process."""
from contextlib import contextmanager, nullcontext
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fxfg_steam_session as broker
from fxfg_guest_focus import FocusedGame
from fxfg_guest_seqpacket import WindowEvent, Refused


class SteamSession(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.data = self.root / "553850-proton-fx-reclaim"
        self.drive = self.data / "pfx/dosdevices/z:"
        self.drive.parent.mkdir(parents=True)
        self.drive.symlink_to("/")
        self.runtime = self.root / "runtime"
        self.args = ["waitforexitandrun", "/game/start_protected_game.exe", "--use-d3d11"]
        self.env = {"SteamAppId": "553850", "PRESSURE_VESSEL_FILESYSTEMS_RW": "/existing"}
        self.session = Mock(binding=("boot", 19), drive="Z", proton=self.root / "isolated/tool/proton")
        self.session.current_binding.return_value = self.session.binding
        self.session.verify_loaded.return_value = True
        self.token = "a" * 32
        self.scope = Path("/run/user/1000/fxfg-window-v1." + self.token)
        self.resources = SimpleNamespace(listener=Mock(), token=self.token, broker_pid=os.getpid(),
                                         companion_directory=self.scope / "companion")
        self.child = Mock()
        self.child.wait.return_value = 17
        self.child.poll.side_effect = [None] * 3 + [17]
        self.deploy = Mock()
        self.deploy.claim.return_value = nullcontext(self.session)
        self.focus = FocusedGame("boot", 83, 677, 42)
        self.event = WindowEvent(1, 72, 83, 42, 10, 11)

        def activate(p):
            self.addCleanup(p.stop)
            return p.start()
        activate(patch.dict(sys.modules, fxfg_guest_deploy=self.deploy))
        activate(patch.object(broker.os, "geteuid", return_value=1000))
        self.prepare = activate(patch.object(broker, "prepare_launch", return_value=nullcontext(self.resources)))
        self.start = activate(patch.object(broker.subprocess, "Popen", return_value=self.child))
        self.focus_sample = activate(patch.object(broker, "read_scoped_focus", return_value=self.focus))
        activate(patch.object(broker.select, "select", return_value=([self.resources.listener], [], [])))
        activate(patch.object(broker.time, "sleep"))
        self.rx = activate(patch.object(broker, "Receiver")).return_value
        self.rx.receive.side_effect = [self.event, None, None, None]

    def dispatch(self):
        return broker.run_if_claimed(self.root, self.data, self.runtime, self.args, self.env)

    def test_steam_dispatch_and_focus_loss(self):
        self.focus_sample.side_effect = [self.focus, self.focus, ValueError("lost")]
        self.assertEqual(self.dispatch(), 17)
        self.start.assert_called_once()
        self.assertEqual(self.start.call_args.args[0], [str(self.runtime), "--verb=waitforexitandrun",
                                                        "--", str(self.session.proton), *self.args])
        env = self.start.call_args.kwargs["env"]
        self.assertEqual(env["PRESSURE_VESSEL_FILESYSTEMS_RW"], "/existing:" + str(self.scope))
        self.assertEqual(env["FXFG_WINDOW_SESSION_V1"], self.token)
        self.assertEqual(env["FXFG_WINDOW_UID_V1"], "1000")
        self.assertEqual(env["FXFG_WINDOW_DOS_DRIVE_V1"], "Z")
        self.assertEqual(env["FXFG_WINDOW_BROKER_PID_V1"], str(os.getpid()))
        self.assertNotIn("FXFG_WINDOW_SESSION_V1", self.env)
        self.session.verify_loaded.assert_called_once_with(677, self.scope / "companion")
        self.assertEqual(self.session.publish.call_args_list, [call(self.event, self.focus),
                                                               call(None, None), call(None, None)])
        self.rx.close.assert_called_once()

    def test_ineligible_never_claims(self):
        for index, value in ((0, "runinprefix"), (1, "installer.exe"), (2, "--use-d3d12")):
            args = self.args[:]
            args[index] = value
            self.assertIsNone(broker.run_if_claimed(self.root, self.data, self.runtime, args, self.env))
        self.env["STEAM_COMPAT_APP_ID"] = "1"
        self.assertIsNone(self.dispatch())
        self.deploy.claim.assert_not_called()
        self.start.assert_not_called()

    def test_missing_or_failed_claim_and_wrong_drive(self):
        self.drive.unlink()
        self.drive.symlink_to(self.root)
        self.assertIsNone(self.dispatch())
        self.deploy.claim.return_value = nullcontext(None)
        self.assertIsNone(self.dispatch())
        self.deploy.claim.side_effect = OSError("inaccessible")
        self.assertIsNone(self.dispatch())
        self.start.assert_not_called()

    def test_loaded_module_mismatch_has_no_admission(self):
        self.session.verify_loaded.return_value = False
        self.assertEqual(self.dispatch(), 17)
        self.assertNotIn(call(self.event, self.focus), self.session.publish.call_args_list)

    def test_detach_in_same_batch_is_not_admitted(self):
        self.rx.receive.side_effect = [self.event, WindowEvent(2, 73, 83, 42, 10, 11), None, None, None]
        self.assertEqual(self.dispatch(), 17)
        self.assertNotIn(call(self.event, self.focus), self.session.publish.call_args_list)
        self.rx.close.assert_called_once()

    def test_teardown_failure_never_retries_child(self):
        @contextmanager
        def failed():
            yield self.resources
            raise OSError("retire failed")
        self.prepare.return_value = failed()
        self.rx.receive.side_effect = Refused("closed")
        self.assertEqual(self.dispatch(), 17)
        self.start.assert_called_once()
        self.assertTrue(self.child.wait.called)
        self.rx.close.assert_called_once()
        self.session.publish.assert_called_once_with(None, None)

    def test_entrypoint_keeps_original_route_when_unclaimed(self):
        tool = self.root / "compatible"
        fex = tool / "rf-fex"
        fex.mkdir(parents=True)
        (fex / "ConfigTemplate.json").write_text('{"Config": {}}')
        wrapper = tool / "run-proton-fx"
        wrapper.write_bytes((SCRIPTS / "run-proton-fx").read_bytes())
        (tool / "fxfg_steam_session.py").touch()
        steam_runtime = self.root / "steamapps/common/SteamLinuxRuntime_4/_v2-entry-point"
        steam_runtime.parent.mkdir(parents=True)
        steam_runtime.touch(mode=0o700)
        provider = self.root / "graphics_provider.json"
        provider.touch()
        self.deploy.claim.return_value = nullcontext(None)
        self.env.update(HOME=str(self.root), STEAM_COMPAT_DATA_PATH=str(self.root / "553850"),
                        STEAM_COMPAT_CLIENT_INSTALL_PATH=str(self.root), STEAM_COMPAT_GRAPHICS_PROVIDER=str(provider))
        with patch.dict(os.environ, self.env, clear=True), patch.object(sys, "argv", [str(wrapper), *self.args]), \
                patch.object(os, "execve") as original:
            runpy.run_path(str(wrapper), run_name="__main__")
        self.deploy.claim.assert_called_once_with(tool, self.data)
        self.deploy.prepare_launch_prefix.assert_called_once()
        original.assert_called_once()
        self.assertEqual(original.call_args.args[1][3], str(tool / "tool/proton"))
        self.assertEqual(original.call_args.args[1][4:], self.args)
        self.assertNotIn("FXFG_WINDOW_SESSION_V1", original.call_args.args[2])
        self.start.assert_not_called()
        # Historical title arguments must not force an incompatible renderer.
        argv = [str(wrapper), *self.args, "--use-d3d12", "--use-vulkan", "--label"]
        with patch.dict(os.environ, self.env, clear=True), patch.object(sys, "argv", argv), \
                patch.object(os, "execve") as original:
            runpy.run_path(str(wrapper), run_name="__main__")
        self.assertEqual(original.call_args.args[1][4:], self.args[:2] + ["--label", "--use-d3d11"])
        self.deploy.prepare_launch_prefix.side_effect = Refused("damaged prefix")
        with patch.dict(os.environ, self.env, clear=True), patch.object(sys, "argv", argv), \
                patch.object(os, "execve") as original, self.assertRaises(SystemExit):
            runpy.run_path(str(wrapper), run_name="__main__")
        original.assert_not_called()
