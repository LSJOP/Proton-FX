from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_session import EvidenceWindow, Feedback, GameSession, GameStream, publish_last_game

GAME = GameStream(553850, 118, "guest-boot-a", 89, 1000, 42, 3, 7)
STEAM = replace(GAME, app_id=769, layer_stream=1)


def frame_samples(start, gen=False):
    for i in range(30):
        frame = int(start) * 30 + i
        yield Feedback(GAME, frame, "render", start + i / 30)
        yield Feedback(GAME, frame, "real", start + i / 30 + 0.01)
        if gen:
            yield Feedback(GAME, frame, "generated", start + i / 30 + 0.02)
        yield Feedback(STEAM, frame, "real", start + i / 30)


def window(start=1, **kwargs):
    return replace(EvidenceWindow(GAME, start, start + 1, True, True, True, False, True, True), **kwargs)


class GameSessionTests(unittest.TestCase):
    def test_gate_requires_contiguous_bound_originals(self):
        session = GameSession()
        for n in range(1, 11):
            self.assertFalse(session.ingest(window(n), frame_samples(n))[1])
        self.assertTrue(session.ingest(window(11), frame_samples(11))[1])
        rates, allowed = session.ingest(window(12, foreground=False), frame_samples(12))
        self.assertFalse(allowed)
        self.assertTrue(all(r is None for r in rates.values()))
        self.assertFalse(session.ingest(window(13), frame_samples(13))[1])

    def test_ignores_other_stream_and_uses_separate_sources(self):
        session = GameSession()
        self.assertEqual(session.ingest(window(1), frame_samples(1))[0]["final_presented_fps"], 30)
        self.assertEqual(session.ingest(window(2, requested=True), frame_samples(2, True))[0]["final_presented_fps"], 60)
        summary = session.summary(GAME)
        self.assertEqual((summary["average_fps"], summary["minimum_fps"], summary["maximum_fps"]), (45, 30, 60))
        self.assertTrue(summary["frame_generation_active"])
        self.assertIsNone(summary["frame_generation_requested"])
        self.assertNotEqual(summary["metric_sources"]["original_render_fps"],
                            summary["metric_sources"]["original_presented_fps"])

    def test_missing_dropped_and_ambiguous_feedback_is_unknown(self):
        for samples in ([], [Feedback(GAME, 1, "real", 0.0)],
                        [Feedback(GAME, 1, "real", 1.1), Feedback(GAME, 1, "real", 1.1)]):
            session = GameSession()
            self.assertIsNone(session.ingest(window(), samples)[0]["final_presented_fps"])
            self.assertIsNone(session.summary(GAME))
        session = GameSession()
        rates, _ = session.ingest(window(presentation_complete=False), frame_samples(1))
        self.assertEqual(rates["original_render_fps"], 30)
        self.assertIsNone(rates["final_presented_fps"])

    def test_identity_recycling_prevents_publish(self):
        session = GameSession()
        session.ingest(window(), frame_samples(1))
        self.assertIsNone(session.summary(replace(GAME, guest_pid_start=999)))
        bad = replace(GAME, layer_generation=99)
        self.assertFalse(session.ingest(window(2, identity=bad), frame_samples(2))[1])
        self.assertIsNone(session.summary(GAME))

    def test_exit_publish_preserves_last_good_and_rejects_symlink(self):
        session = GameSession()
        session.ingest(window(), frame_samples(1))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            path = root / "last-game.json"
            self.assertTrue(publish_last_game(root, session.summary(GAME)))
            self.assertEqual(json.loads(path.read_text())["average_fps"], 30)
            self.assertFalse(publish_last_game(root, None))
            self.assertEqual(json.loads(path.read_text())["average_fps"], 30)
            path.rename(root / "old.json")
            path.symlink_to(root / "old.json")
            with self.assertRaises(ValueError):
                publish_last_game(root, session.summary(GAME))
            self.assertTrue(path.is_symlink())
