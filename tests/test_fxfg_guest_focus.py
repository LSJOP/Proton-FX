import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_focus import FocusRefused, read_game_focus
from fxfg_window_binding import join_guest_wine_witness


class GuestFocusTests(unittest.TestCase):
    def setUp(self):
        self.root = "GAMESCOPE_FOCUSED_APP(CARDINAL) = 553850\nGAMESCOPE_FOCUSED_WINDOW(CARDINAL) = 0x180003\n"
        self.window = "STEAM_GAME(CARDINAL) = 553850\n_NET_WM_PID(CARDINAL) = 45\n"
        self.process = (123456, "/user.slice/user-1000.slice/user@1000.service/app.slice/app-steam-app553850-2.scope", ":1")
        self.boot = "26797ff6-d289-44d6-91e2-7c4bc7bed331"

    def read(self, roots=None, window=None, processes=None):
        roots = iter(roots or [self.root, self.root])
        processes = iter(processes or [self.process, self.process])
        args = []

        def xprop(display, xid):
            args.append((display, xid))
            return next(roots) if xid is None else (self.window if window is None else window)

        result = read_game_focus(self.boot, ":1", xprop=xprop, process=lambda pid: next(processes))
        return result, args

    def test_cross_display_and_process_epoch(self):
        r, args = self.read()
        self.assertEqual(args, [(":0", None), (":1", 0x180003), (":0", None), (":1", 0x180003)])
        self.assertEqual((r.boot, r.xid, r.linux_pid, r.linux_start), (self.boot, 0x180003, 45, 123456))

    def test_join_only_accepts_matching_verified_wineserver_reply(self):
        current, _ = self.read()
        reply = {"schema": 1, "xid": current.xid, "hwnd": 65538, "windows_pid": 32}
        values = dict(observed_at=10.5, expected_server="scope:45", reply_server="scope:45", reply=reply)
        self.assertTrue(join_guest_wine_witness(current, **values).valid())
        for bad in ({"reply_server": "scope:99"}, {"observed_at": 0},
                    {"reply": reply | {"xid": 33}}, {"reply": reply | {"hwnd": True}},
                    {"reply": reply | {"schema": True}}):
            self.assertIsNone(join_guest_wine_witness(current, **(values | bad)))

    def test_missing_optional_steam_game_atom_still_requires_the_exact_steam_scope(self):
        for miss in ("not found.", "no such atom on any window."):
            w = f"STEAM_GAME:  {miss}\n_NET_WM_PID(CARDINAL) = 45\n"
            focus, _ = self.read(window=w)
            self.assertEqual(focus.linux_pid, 45)
            with self.assertRaises(FocusRefused):
                self.read(window=w, processes=[(123456, "/unrelated.scope", ":1")]*2)
        with self.assertRaises(FocusRefused):
            self.read(window="STEAM_GAME(STRING) = 553850\n_NET_WM_PID(CARDINAL) = 45\n")

    def test_foreign_window_moved_focus_wrong_display_reused_pid_refused(self):
        for case in (
            {"roots": [self.root, self.root.replace("553850", "769")]},
            {"window": self.window.replace("553850", "769")},
            {"window": self.window.replace("(CARDINAL) = 45", "(STRING) = 45")},
            {"window": self.window + "_NET_WM_PID(CARDINAL) = 46\n"},
            {"processes": [self.process, (123457, *self.process[1:])]},
            {"processes": [(self.process[0], self.process[1].replace("553850", "9"), ":1")]*2},
            {"processes": [(self.process[0], self.process[1], ":0")]*2},
        ):
            with self.subTest(case=case), self.assertRaises(FocusRefused):
                self.read(**case)
