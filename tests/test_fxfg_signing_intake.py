import io
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fxfg_signing_intake as intake


def sha(data):
    return intake.sha256(data).hexdigest()


class ProtectedIntakeTests(unittest.TestCase):
    def setUp(self):
        self.names = {
            "approval.json": b'{"fixture":true}',
            "evidence.json": b'{"fixture":true}',
            "fxfg-public.raw": b"x" * 32,
            "owner-receive-public.pem": b"synthetic-public",
            "payload/libwmtr_host.dylib": b"not executable",
        }
        component = {"sourceCommit": "a" * 40, "version": "0.1.0-beta.1",
                     "files": [{"path": "libwmtr_host.dylib", "bytes": 14, "sha256": sha(b"not executable")}]}
        self.names["feed.json"] = json.dumps({"component": component}).encode()
        self.offer = dict(schema=1, runId=25, runAttempt=2, artifactId=40, workflowId=42,
                          archiveSHA256="b"*64, sourceCommit="a"*40,
                          approvalSHA256=sha(self.names["approval.json"]),
                          ownerReceiveKeySHA256=sha(self.names["owner-receive-public.pem"]))
        repo = {"full_name": intake.REPO}
        self.run = dict(id=25, run_attempt=2, workflow_id=42, head_sha="a"*40, head_repository=repo,
                        repository=repo, path=intake.WORKFLOW, head_branch="dev/fxfg", event="push",
                        status="completed", conclusion="success", run_started_at="2026-12-12T11:00:00Z",
                        updated_at="2026-12-12T11:05:00Z")
        self.artifact = dict(id=40, name=intake.ARTIFACT, expired=False, digest="sha256:"+"b"*64,
                             size_in_bytes=512, created_at="2026-12-12T11:01:00Z",
                             workflow_run={"id": 25, "head_sha": "a"*40, "head_branch": "dev/fxfg"})

    def test_descriptor_must_be_pinned(self):
        valid = json.dumps(self.offer).encode()
        self.assertEqual(intake.review(valid, sha(valid)), self.offer)
        bad = valid.replace(b'"schema": 1,', b'"schema": 1, "schema": 1,')
        for raw, fingerprint in ((valid, ""), (valid+b" ", sha(valid)), (bad, sha(bad))):
            with self.assertRaises(intake.Refused):
                intake.review(raw, fingerprint)

    def test_artifact_provenance(self):
        intake.provenance(self.offer, self.run, self.artifact)
        for change in ({"name": "fxfg-arm64-compile-fixture"}, {"expired": True}, {"digest": "sha256:"+"c"*64},
                       {"created_at": "2026-12-12T10:55:00Z"}, {"size_in_bytes": intake.ARCHIVE_LIMIT+1}):
            with self.assertRaises(intake.Refused):
                intake.provenance(self.offer, self.run, {**self.artifact, **change})
        for change in ({"event": "pull_request"}, {"run_attempt": 1}, {"head_repository": {"full_name": "fork/Proton-FX"}},
                       {"path": ".github/workflows/stable.yml"}, {"conclusion": "failure"}):
            with self.assertRaises(intake.Refused):
                intake.provenance(self.offer, {**self.run, **change}, self.artifact)

    def test_download_redirect_allowlist(self):
        self.assertTrue(intake.valid_blob_url("https://example.blob.core.windows.net/path?sig=fixture"))
        for url in ("https://evil.example/path?sig=fixture", "http://example.blob.core.windows.net/a?x=1",
                    "https://example.blob.core.windows.net.evil.example/a?x=1",
                    "https://user@example.blob.core.windows.net/a?x=1",
                    "https://example.blob.core.windows.net:444/a?x=1"):
            self.assertFalse(intake.valid_blob_url(url))

    def write_zip(self, path, entries, link=None):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
            for name, data in entries.items():
                if name == link:
                    entry = zipfile.ZipInfo(name)
                    entry.create_system = 3
                    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                    out.writestr(entry, data)
                else:
                    out.writestr(name, data)
        path.write_bytes(archive.getvalue())

    def test_zip_allowlist_and_no_metadata_mode_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            z = work / "staged.zip"
            self.write_zip(z, self.names)
            dest = work / "good"
            intake.extract(self.offer, z, dest)
            self.assertEqual((dest/"payload/libwmtr_host.dylib").read_bytes(), b"not executable")
            self.assertFalse((dest/"payload/libwmtr_host.dylib").stat().st_mode & 0o111)
            self.assertEqual(sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()),
                             sorted(self.names))
            for index, change in enumerate(({"payload/../escape": b"x"}, {"PAYLOAD/libwmtr_host.dylib": b"x"},
                                            {"fixture.py": b"unit test, not executed"},
                                            {"payload/libwmtr_host.dylib": b"not executablx"},
                                            {"owner-receive-public.pem": b"unreviewed alternate"})):
                self.write_zip(z, {**self.names, **change})
                with self.assertRaises(intake.Refused):
                    intake.extract(self.offer, z, work / f"rejected-{index}")
            self.write_zip(z, self.names, link="payload/libwmtr_host.dylib")
            with self.assertRaises(intake.Refused):
                intake.extract(self.offer, z, work / "rejected-link")


if __name__ == "__main__":
    unittest.main()
