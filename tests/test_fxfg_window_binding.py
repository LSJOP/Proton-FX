from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_window_binding import GuestWitness, LayerWitness, qualify

START = GuestWitness(10, "verified-boot-A", "server-A", 553850, 553850, 42, 42,
                     4002, 973444, 227, 0x10072, True, True)
END = replace(START, observed_at=10.4)
LAYER = LayerWitness(10.2, 455, 0x10072, 79, 4, True, True, True)


class BindingTests(unittest.TestCase):
    def test_exact_match_preserves_distinct_pid_namespaces(self):
        s = qualify(START, END, [LAYER], worker_pid=455)
        self.assertEqual((s.guest_pid, s.layer_stream, s.layer_generation), (4002, 79, 4))
        self.assertNotEqual(START.windows_pid, s.guest_pid)

    def test_rejects_stale_or_recycled_guest_identity(self):
        for e in (replace(END, observed_at=20), replace(END, linux_pid_start=2),
                  replace(END, focus_xid=8), replace(END, exact_wine_server=False),
                  replace(END, focus_app=769), replace(END, real_game_process=False),
                  replace(END, windows_pid=91), replace(END, selected_wine_server="server-B")):
            self.assertIsNone(qualify(START, e, [LAYER], worker_pid=455))

    def test_rejects_ambiguous_wrong_or_hidden_host_layer(self):
        for layers in ([LAYER, replace(LAYER, generation=88, visible=False)],
                       [replace(LAYER, hwnd=1)], [replace(LAYER, observed_at=10.5)],
                       [replace(LAYER, worker_pid=412)], [replace(LAYER, attached=False)],
                       [replace(LAYER, foreground=False)], [replace(LAYER, visible=False)]):
            self.assertIsNone(qualify(START, END, layers, worker_pid=455))
