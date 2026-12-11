from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_service_probe import make_payload, probe


class ProbeTests(unittest.TestCase):
    def test_absence_never_activates_or_changes_path(self):
        game = object()
        def refuse(focus):
            self.assertIs(focus, game)
            raise ValueError("private data must not escape")
        self.assertEqual(probe(lambda: game, refuse), "no_verified_service")

    def test_service_owner_requires_focus_bracket(self):
        game = object()
        reads = iter((game, object()))
        self.assertEqual(probe(lambda: next(reads), lambda focus: object()), "focus_unverified")
        reads = iter((game, game))
        self.assertEqual(probe(lambda: next(reads), lambda focus: object()), "verified_service")

    def test_start_requires_live_focus_and_payload_has_no_local_import_paths(self):
        def refuse():
            raise ValueError()
        self.assertEqual(probe(refuse, self.fail), "focus_unverified")
        payload = make_payload()
        compile(payload, "<probe-stdin>", "exec")
        self.assertNotIn(str(Path(__file__).resolve().parents[1]), payload)
        for module in ("fxfg_guest_focus", "fxfg_wineserver_identity", "fxfg_steam_container_service"):
            self.assertIn(repr(module), payload)


if __name__ == "__main__":
    unittest.main()
