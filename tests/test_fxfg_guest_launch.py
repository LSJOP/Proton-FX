from contextlib import contextmanager
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_launch import prepare_launch, Refused
from test_fxfg_guest_runtime_pair import fixture


@unittest.skipUnless(sys.platform == "linux", "requires Linux atomic RENAME_NOREPLACE")
class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.listener = Mock()
        self.pair = fixture()
        self.binding = ("verified-boot", "verified-account", "verified-disk", "verified-worker")

        @contextmanager
        def endpoint(token):
            self.assertEqual(len(token), 32)
            yield self.listener, self.root

        p = patch("fxfg_guest_launch.launch_endpoint", side_effect=endpoint)
        self.endpoint = p.start()
        self.addCleanup(p.stop)

    def test_prepared_pair_retired_after_owned_session(self):
        with prepare_launch(self.binding, lambda: self.binding, self.pair) as resources:
            self.assertIs(resources.listener, self.listener)
            self.assertEqual(len(list(resources.companion_directory.iterdir())), 2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_changed_launch_binding_rolls_back_before_dispatch(self):
        current = Mock(side_effect=(self.binding, ("new-boot",)))
        with self.assertRaisesRegex(Refused, "binding changed"):
            with prepare_launch(self.binding, current, self.pair):
                self.fail("dispatch must not run")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_entry_mismatch_never_opens_endpoint(self):
        with self.assertRaises(Refused):
            with prepare_launch(self.binding, lambda: None, self.pair):
                pass
        self.endpoint.assert_not_called()

    def test_foreign_file_not_deleted_on_retire(self):
        with self.assertRaisesRegex(Refused, "contents changed"):
            with prepare_launch(self.binding, lambda: self.binding, self.pair) as resources:
                (resources.companion_directory / "foreign").write_text("keep")
        self.assertEqual((self.root / "companion" / "foreign").read_text(), "keep")
        self.assertEqual(len(list((self.root / "companion").iterdir())), 3)
