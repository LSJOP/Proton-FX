import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_wineserver_identity import select_listener


class WineListenerTests(unittest.TestCase):
    def row(self, inode=713, flags="00010000", socket="socket", kind="0001", state="01"):
        return f"0000: 00000002 00000000 {flags} {kind} {state} {inode} {socket}"

    def test_pid_owns_the_listening_wine_unix_stream(self):
        self.assertEqual(select_listener(self.row(), {713}, "/tmp/.wine-1000/server-8-7/socket"), 713)

    def test_refuses_foreign_dead_unrelated_or_duplicate_socket(self):
        for net, owned in (
            (self.row(), {714}),
            (self.row(flags="00000000"), {713}),
            (self.row(socket="someone_else"), {713}),
            (self.row(kind="0002"), {713}),
            (self.row(state="03"), {713}),
            ("\n".join([self.row(), self.row(inode=714)]), {713, 714}),
        ):
            self.assertIsNone(select_listener(net, owned, "/tmp/.wine-1000/server-8-7/socket"))
