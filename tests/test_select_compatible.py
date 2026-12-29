import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import select_compatible as selector


class SteamMappingTests(unittest.TestCase):
    others = {"0": {"name": "wildcard"}, "42": {"name": "other"}}
    standard = {"name": selector.TOOL_ID, "config": "", "priority": "250"}

    def modern(self):
        def parse(text):
            return json.loads(text), {}, {}

        def edit(text, parsed, removed, migrated, added):
            self.assertEqual(parse(text), parsed)
            self.assertEqual(removed, set())
            entries, _, _ = parsed
            self.assertEqual([*migrated, *added], [selector.HD2])
            for key, name in migrated.items():
                entries[key]["name"] = name
            for key, name in added.items():
                self.assertNotIn(key, entries)
                entries[key] = {**self.standard, "name": name}
            return json.dumps(entries)

        return {"vdf_entries": parse, "mappings": lambda parsed: parsed[0], "edit_mappings": edit}

    def test_legacy_text_and_modern_parsed_api(self):
        legacy = {"mappings": json.loads,
                  "set_mapping": lambda s, k, fields: json.dumps({**json.loads(s), k: fields})}
        for fx in (legacy, self.modern()):
            with self.subTest(helper=tuple(fx)):
                result = selector.select_mapping(fx, json.dumps(self.others), selector.TOOL_ID)
                self.assertEqual(selector.read_mappings(fx, result), {**self.others, selector.HD2: self.standard})
                restored = selector.select_mapping(fx, result, selector.JE)
                self.assertEqual(selector.read_mappings(fx, restored)[selector.HD2]["name"], selector.JE)

    def test_modern_name_change_preserves_custom_fields_and_round_trips(self):
        fx = self.modern()
        previous = {"name": selector.JE, "priority": "345", "config": "keep", "extra": "keep"}
        source = json.dumps({**self.others, selector.HD2: previous})
        result = selector.select_mapping(fx, source, selector.TOOL_ID)
        self.assertEqual(selector.select_mapping(fx, result, selector.JE), source)
        self.assertEqual(selector.select_mapping(fx, result, selector.TOOL_ID), result)

    def test_unrecognized_or_out_of_scope_changes_rejected_before_replace(self):
        for fx, prior in (({}, self.others), (self.modern(), {selector.HD2: None}),
                          (self.modern(), {selector.HD2: {}}),
                          ({**self.modern(), "edit_mappings": lambda *a: json.dumps({selector.HD2: self.standard})},
                           self.others)):
            with self.subTest(helper=tuple(fx), prior=prior), TemporaryDirectory() as folder:
                steam = Path(folder).resolve()
                config = steam / "config/config.vdf"
                config.parent.mkdir()
                config.write_text(json.dumps(prior))
                with patch.object(selector, "helper", return_value=fx), patch.object(selector, "check"), \
                        patch.object(selector, "require_steam_stopped"), self.assertRaises(ValueError):
                    selector.select(steam, selector.TOOL_ID)
                self.assertEqual(config.read_text(), json.dumps(prior))


if __name__ == "__main__":
    unittest.main()
