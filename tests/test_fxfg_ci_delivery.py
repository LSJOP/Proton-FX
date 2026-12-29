"""Compatible is handed to the launcher as a single pinned tree."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import package_compatible_beta as ci


class Delivery(unittest.TestCase):
    def setUp(self):
        self.pin = ci.delivery_lock()
        self.lock = ci.compatible_lock()
        self.raw = (ci.ROOT / "manifests/fxfg-release.json").read_bytes()
        self.release = ci.validate_locks(self.pin, self.lock, self.raw)

    def test_locked_guest_binding(self):
        guest = self.lock["guest"]
        for version in (guest["componentVersion"], "0.1.0-beta.3", "0.1.0-beta.4", "0.1.0-beta.6"):
            raw = ci.canonical(dict(self.release, componentVersion=version))
            files = {**self.pin["files"], ci.LOCK: sha256(raw).hexdigest()}
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "Unexpected Guest"):
                ci.validate_locks(dict(self.pin, files=files), self.lock, raw)
        for key in ("wineMetalPESHA256", "wineMetalELFSHA256", "componentVersion", "baseTool", "wineMetalSlots"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                ci.validate_locks(self.pin, dict(self.lock, guest=dict(guest, **{key: "invalid"})), self.raw)
        for path in (ci.HOST, ci.DEPLOY, ci.DISPATCH, "Compatible/installer.tar.gz", "Guest/x86_64-unix/winepulse.so"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                ci.validate_locks(dict(self.pin, files={**self.pin["files"], path: "0" * 64}), self.lock, self.raw)

    def test_the_official_host_is_not_the_legacy_component_target(self):
        plain = self.release["plainHost"]
        for key in ("fxVersion", "fxBuild", "fxGitCommit", "officialWMTRSHA256", "layerSHA256"):
            raw = ci.canonical(dict(self.release, plainHost={**plain, key: self.release.get(key)}))
            pin = dict(self.pin, files={**self.pin["files"], ci.LOCK: sha256(raw).hexdigest()})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "plain Compatible host"):
                ci.validate_locks(pin, self.lock, raw)

    def test_wrong_source_and_data_commit(self):
        with patch.dict(ci.os.environ, {"GITHUB_SHA": "f" * 40}), patch.object(ci, "git", return_value=b"a" * 40):
            with self.assertRaisesRegex(ValueError, "checkout"):
                ci.verify_sources(self.pin, self.release)
        for source in ("main", "HEAD", "0" * 39, "1" * 40 + "~"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                ci.validate_locks(dict(self.pin, dataCommit=source), self.lock, self.raw)

    def test_missing_extra_symlink_duplicate_and_corrupted_blob(self):
        name = "Notices/test.txt"
        pin = dict(dataCommit="a" * 40, files={name: sha256(b"test").hexdigest()})
        entry = b"100644 blob 123 4\tpayload/Notices/test.txt\0"
        for tree, contents in ((b"", b""), (entry.replace(b"100644", b"120000"), b"test"),
                               (entry.replace(b"payload/Notices", b"payload/.."), b"test"),
                               (entry + entry, b"test"), (entry, b"tEst"),
                               (entry + b"100644 blob 456 4\treceipt.json\0", b"test")):
            with self.subTest(tree=tree), patch.object(ci, "git", side_effect=[b"commit\n", tree, contents]):
                with self.assertRaises(ValueError):
                    ci.read_payload(pin)

    def test_library_matches_advertised_deployment_target(self):
        good = b"MTLB...air64_v28-apple-macosx26.0.0"
        ci.verify_binary("FXFGInputs.metallib", good)
        newer = b"air64_v29-apple-macosx27.3.0"
        for invalid in (b"MTLB", b"MTLB" + newer, good + newer, good.replace(b"26.0.0", b"26.1.0")):
            with self.subTest(binary=invalid), self.assertRaises(ValueError):
                ci.verify_binary("FXFGInputs.metallib", invalid)

    def test_reject_wrong_architecture(self):
        for path in (ci.HOST, "Guest/wrong.dll", "Guest/wrong.so", "FXFGInputs.metallib"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                ci.verify_binary(path, b"MZ" + b"\x00" * 64)

    def test_stale_dispatch_never_published(self):
        blobs = {ci.LOCK: self.raw, ci.DEPLOY: ci.canonical(self.lock["guest"]), ci.DISPATCH: b"stale"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(ci, "read_payload", return_value=blobs), \
                patch.object(ci, "verify_sources", return_value="1" * 40):
            out = Path(tmp) / "result"
            with self.assertRaisesRegex(ValueError, "Dispatcher"):
                ci.package(out)
            self.assertFalse(out.exists())

    def test_launcher_manifest_is_flat_and_bound_to_current_source(self):
        source = "e" * 40
        m = ci.manifest(source, self.release, self.lock["guest"], {ci.LOCK: self.raw})
        self.assertEqual(m["sourceCommit"], source)
        self.assertEqual(m["version"], "0.1.0-beta.5")
        self.assertEqual(m["guestRuntime"]["componentVersion"], "0.1.0-beta.2")
        self.assertEqual(m["architecture"], "arm64")
        self.assertEqual(m["channel"], "beta")
        self.assertEqual(m["renderExtent"], dict(width=1920, height=1080))
        self.assertFalse({"releaseIntent", "acceptance", "payloadBaseURL", "component", "signature"} & m.keys())
        self.assertNotIn("productionWindowEvidenceSHA256", m["guestRuntime"])
        self.assertEqual(m["guestRuntime"]["deploymentManifestSHA256"], self.pin["files"][ci.DEPLOY])
        self.assertEqual(m["files"], [dict(path=ci.LOCK, bytes=len(self.raw), sha256=self.pin["files"][ci.LOCK])])
        self.assertEqual(json.loads(ci.canonical(m)), m)
