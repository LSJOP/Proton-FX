import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from preflight_fxfg_runtime_cache import cache_preflight


@unittest.skipIf(os.geteuid() == 0, "DEV preflight is unprivileged")
class RuntimeCacheTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.depot = Path(td.name).resolve() / "SteamLinuxRuntime_4"
        self.source = self.depot / "platform" / "files"
        self.var = self.depot / "var"
        self.wrapper = self.depot / "pressure-vessel/bin/pressure-vessel-wrap"
        self.source.mkdir(parents=True)
        self.var.mkdir()
        self.wrapper.parent.mkdir(parents=True)
        self.wrapper.write_text("#!/bin/sh\nexit 77\n")
        self.wrapper.chmod(0o700)

    def check(self, source=None, variable=None):
        return cache_preflight(self.depot, source or self.source, variable or self.var)

    def test_valid_only_emits_metadata(self):
        result = self.check()
        self.assertEqual(result["variable_dir_option"], "--variable-dir=" + str(self.var))
        self.assertFalse(result["tested_launch"])
        self.assertEqual(list(self.var.iterdir()), [])

    def test_missing_var_not_created(self):
        self.var.rmdir()
        with self.assertRaises(OSError):
            self.check()
        self.assertFalse(self.var.exists())

    def test_link_to_other_data_not_accepted(self):
        self.var.rmdir()
        self.var.symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.check()

    def test_group_writable_var_rejected(self):
        self.var.chmod(0o770)
        with self.assertRaises(ValueError):
            self.check()

    def test_var_is_not_runtime_source(self):
        with self.assertRaises(ValueError):
            self.check(source=self.var)

    def test_does_not_allow_root(self):
        with mock.patch("preflight_fxfg_runtime_cache.os.geteuid", return_value=0):
            with self.assertRaises(ValueError):
                self.check()
