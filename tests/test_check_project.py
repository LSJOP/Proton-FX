import json
import unittest

from scripts.check_project import ROOT, check_manifest


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "manifests/upstreams.json").read_text())

    def test_current_manifest(self):
        check_manifest(self.manifest)

    def test_reject_moving_source_refs(self):
        self.manifest["components"][0]["commit"] = "main"
        with self.assertRaises(ValueError):
            check_manifest(self.manifest)

    def test_reject_duplicate_component(self):
        self.manifest["components"].append(self.manifest["components"][0])
        with self.assertRaises(ValueError):
            check_manifest(self.manifest)
