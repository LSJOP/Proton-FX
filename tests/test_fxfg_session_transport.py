from dataclasses import replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_session import EvidenceWindow, Feedback
from fxfg_session_transport import GuestExit, SessionTransport
from fxfg_window_binding import GuestWitness, LayerWitness


class TransportTests(unittest.TestCase):
    def sample(self, transport):
        source = GuestWitness(10, "boot", "wine", 553850, 553850, 33, 33,
                              100, 200, 123, 345, True, True)
        layer = LayerWitness(10.8, 17, 345, 7, 8, True, True, True)
        identity = transport.bind(source, replace(source, observed_at=12), [layer])
        self.assertIsNotNone(identity)
        window = EvidenceWindow(identity, 10.25, 11.75, True, True, True, False, True, True)
        return window, [Feedback(identity, 1, "real", 11), Feedback(identity, 1, "render", 10.75)]

    def test_atomic_exit_record_requires_exact_process_and_positive_feedback(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            rates, gate = pipe.submit(*self.sample(pipe))
            self.assertFalse(gate)
            self.assertIsNotNone(rates["final_presented_fps"])
            self.assertTrue(pipe.exit(GuestExit("boot", 100, 200, "exit", 12)))
            summary = json.loads((root / "last-game.json").read_text())
            self.assertEqual(summary["fps_scope"], "verified_game_stream")
            self.assertEqual(summary["generated_presented_fps"], 0)
            self.assertFalse(pipe.exit(GuestExit("boot", 100, 200, "exit", 12)))

    def test_stale_bracket_or_other_stream_never_emits(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            transport = SessionTransport(root, worker_pid=17)
            window, data = self.sample(transport)
            for rejected, receipts in [
                (replace(window, end=12.1), data),
                (window, [replace(data[0], identity=replace(window.identity, layer_stream=8))]),
            ]:
                rates, gate = transport.submit(rejected, receipts)
                self.assertTrue(all(value is None for value in rates.values()))
                self.assertFalse(gate)
            self.assertFalse(transport.exit(GuestExit("boot", 100, 200, "exit", 12)))
            self.assertFalse((root / "last-game.json").exists())

    def test_shutdown_or_pid_recycle_preserves_existing_file(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            path = root / "last-game.json"
            path.write_text('old')
            for wrong in [GuestExit("boot", 100, 200, "shutdown", 12),
                          GuestExit("boot", 100, 201, "exit", 12),
                          GuestExit("boot", 100, 200, "exit", 11.25)]:
                transport = SessionTransport(root, worker_pid=17)
                transport.submit(*self.sample(transport))
                self.assertFalse(transport.exit(wrong))
                self.assertEqual(path.read_text(), 'old')
