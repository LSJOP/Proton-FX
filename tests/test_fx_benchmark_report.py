import copy
import csv
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / "scripts" / "fx_benchmark_report.py"
spec = importlib.util.spec_from_file_location("fx_benchmark_report", path)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def trial(name, fps):
    def value(n):
        return {"value": n, "source": "fixture", "definition": "fixture-v1",
                "window": "w120", "evidence": "synthetic"}
    return {
        "schema": 1, "id": name, "started_at": "2026-01-01T00:00:00Z",
        "comparison_conditions": dict.fromkeys(report.MATCH_KEYS, "fixture"),
        "valid": True,
        "performance": {"valid_seconds": value(120), "original_fps": value(fps)},
    }


class TestBenchmarkReport(unittest.TestCase):
    def test_explicit_metalfx_axis_requires_same_stack(self):
        a, b = trial("OFF", 60), trial("ON", 58)
        for r in (a, b):
            r["comparison_conditions"].update(metalfx=r["id"], runtime_stack="DXMT fixture")
        self.assertFalse(report.matching([a,b]))
        a["comparison_axis"] = b["comparison_axis"] = "metalfx"
        self.assertTrue(report.matching([a,b]))
        b["comparison_conditions"]["runtime_stack"] = "other"
        self.assertFalse(report.matching([a,b]))

    def test_matched_metrics_and_missing(self):
        a, b = trial("A", 40), trial("B", 50)
        found = io.StringIO()
        report.markdown(report.grouped([a, b]), found)
        self.assertIn("| Original average FPS (FPS) | 40 (synthetic) | 50 (synthetic) | 10 | 25% |", found.getvalue())
        self.assertIn("| Actual presented FPS (FPS) | N/A | N/A | N/A | N/A |", found.getvalue())

    def test_incompatible_conditions_and_source_block_deltas(self):
        a, b = trial("A", 40), trial("B", 50)
        b["comparison_conditions"]["window"] = "different"
        self.assertFalse(report.matching([a, b]))
        b = copy.deepcopy(a)
        b["id"] = "B"
        b["performance"]["original_fps"]["source"] = "different"
        found = io.StringIO()
        report.markdown([a, b], found)
        self.assertIn("| Original average FPS (FPS) | 40 (synthetic) | 40 (synthetic) | N/A | N/A |", found.getvalue())

    def test_csv_distinguishes_real_zero_and_unavailable(self):
        a = trial("A", 0)
        found = io.StringIO()
        report.as_csv([a], found)
        rows = {r["key"]: r for r in csv.DictReader(io.StringIO(found.getvalue()))}
        self.assertEqual(rows["original_fps"]["value"], "0")
        self.assertEqual(rows["presented_fps"]["value"], "N/A")
        self.assertEqual(rows["steam_launch"]["value"], "not tested")

    def test_jsonl_load_and_provenance_required(self):
        a, b = trial("A", 40), trial("B", 50)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "result.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in (a, b)), encoding="utf-8")
            self.assertEqual(report.grouped(report.load(p)), [a, b])
        a["performance"]["original_fps"]["source"] = ""
        with self.assertRaises(ValueError):
            report.grouped([a])


if __name__ == "__main__":
    unittest.main()
