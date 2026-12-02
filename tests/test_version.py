from pathlib import Path
import tempfile
import unittest

from scripts.protonfx_version import ROUTES, SEMVER, label_registration, tool_label


class VersionTests(unittest.TestCase):
    def test_semver_prerelease(self):
        for accepted in ("0.1.0", "1.0.0-rc.1", "1.0.0-beta+build.01"):
            self.assertIsNotNone(SEMVER.fullmatch(accepted))
        for rejected in ("v0.1.0", "01.2.3", "1.0.0-alpha.01", "1.0.0-"):
            self.assertIsNone(SEMVER.fullmatch(rejected))

    def test_relabel_preserves_id_and_is_idempotent(self):
        for route, (tool_id, _) in ROUTES.items():
            with self.subTest(route=route), tempfile.TemporaryDirectory() as directory:
                manifest = Path(directory).resolve() / "compatibilitytool.vdf"
                text = f'"{tool_id}"\n{{\n  "display_name" "Original Name"\n}}\n'
                manifest.write_text(text)
                label_registration(manifest, route)
                label_registration(manifest, route)
                self.assertEqual(manifest.read_text(), text.replace("Original Name", tool_label(route)))

    def test_rejects_other_tool(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory).resolve() / "compatibilitytool.vdf"
            text = '"another-tool"\n{\n  "display_name" "Original Name"\n}\n'
            manifest.write_text(text)
            with self.assertRaises(ValueError):
                label_registration(manifest, "compatible")
            self.assertEqual(manifest.read_text(), text)
