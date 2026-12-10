import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("verify_fxfg_fixture", Path(__file__).resolve().parents[1] / "scripts/verify_fxfg_fixture.py")
receipt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipt)


def rows(rate):
    prefix = f"FXFG_RECEIPT fixture-111-{rate}-1"
    return [f"{prefix},{n},{kind},{20+(n-phase)/rate:.12f}\n"
            for n in range(1, rate+12) for kind, phase in (("real",0),("generated",.5))]


class TestFixtureReceipt(unittest.TestCase):
    def test_both_cadences(self):
        for r in (30,60):
            result = receipt.verify(reversed(rows(r)), r)
            self.assertAlmostEqual(result["original_fps"], r, places=6)
            self.assertAlmostEqual(result["displayed_fps"], 2*r, places=6)
            self.assertFalse(result["game_validated"])

    def test_invalid_or_missing_callbacks(self):
        valid = rows(30)
        index = 25
        for edited in (valid[:index]+valid[index+1:], valid+[valid[index]],
                       valid[:index]+[valid[index].rsplit(",",1)[0]+",0\n"]+valid[index+1:],
                       valid[:index]+[valid[index].rsplit(",",1)[0]+",200\n"]+valid[index+1:]):
            with self.assertRaises(ValueError):
                receipt.verify(edited,30)

    def test_no_laundering_game_or_multilane(self):
        valid = rows(60)
        duplicate_lane = [r.replace("fixture-111", "fixture-222") for r in valid]
        with self.assertRaises(ValueError):
            receipt.verify(valid + duplicate_lane,60)
        self.assertFalse(receipt.verify(valid + duplicate_lane,60,"fixture-111-60-1")["game_validated"])
        with self.assertRaises(ValueError):
            receipt.verify([s.replace("fixture-", "game-") for s in valid],60)
