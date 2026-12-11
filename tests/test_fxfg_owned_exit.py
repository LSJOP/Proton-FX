from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_owned_exit import ExitObservation, attest_owned_exit
from fxfg_session import GameStream


class OwnedExitTests(unittest.TestCase):
    def test_requires_exact_epoch_and_fresh_normal_fx_record(self):
        before = 1760000000.0
        ended = datetime.fromtimestamp(before+5, tz=timezone.utc).isoformat()
        row = {"ended": ended, "report": {"appid": 553850, "end": "exit", "launched": True,
               "gfx": "dxmt", "sid": "12345678-aaaa-bbbb-cccc-123456789012", "v": 2}}
        stream = GameStream(553850, 17, "boot", 9, 11, 31, 41, 42)
        gone = ExitObservation("boot", 9, 11, 15.3, before+5.3, "gone")
        inputs = dict(stream=stream, departure=gone, verified_worker_pid=17, previous_sids=set(),
                      rows=[row], last_seen_monotonic=13, last_seen_wall=before+3)
        accepted = attest_owned_exit(**inputs)
        self.assertIsNotNone(accepted)
        self.assertEqual(accepted.reason, "exit")
        for changed in (
            {"departure": replace(gone, state="reused")}, {"departure": replace(gone, boot="other")},
            {"departure": replace(gone, start=999)}, {"verified_worker_pid": 18},
            {"rows": [row | {"report": row["report"] | {"end": "shutdown"}}]},
            {"rows": [row, row]}, {"previous_sids": {row["report"]["sid"]}},
            {"departure": replace(gone, wall=before+300)},
        ):
            with self.subTest(changed=changed):
                self.assertIsNone(attest_owned_exit(**(inputs | changed)))
