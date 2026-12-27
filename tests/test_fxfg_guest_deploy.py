"""Exercise Guest transactions in a private synthetic Steam tree, without FX."""
import errno
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fxfg_guest_deploy as deploy
from fxfg_guest_focus import FocusedGame
from fxfg_guest_seqpacket import Refused, WindowEvent

BOOT = "00000000-1111-2222-3333-444444444444"
EPOCH = "ab" * 32


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.chmod(0o600)
    return hashlib.sha256(data).hexdigest()


class GuestDeploy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / deploy.TOOL
        self.data = base / "553850-proton-fx-reclaim"
        self.runtime = base / "runtime"
        self.upload = self.runtime / "upload"
        self.cache = base / "cache"
        for directory in (self.runtime, self.upload, self.cache, self.data):
            directory.mkdir(mode=0o700)
        boot = base / "boot"
        boot.write_text(BOOT + "\n")
        self.clock = 500.0
        for target, name, value in (
                (deploy, "BOOT", boot), (deploy, "__file__", str(self.root / "fxfg_guest_deploy.py")),
                (deploy, "runtime", lambda: self.runtime), (deploy, "cache_dir", lambda: self.cache),
                (deploy.time, "monotonic", lambda: self.clock)):
            p = patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

        files = {
            deploy.DXMT: b"new DXMT",
            deploy.PULSE: b"new pulse",
            deploy.WINDOW_PE: b"MZ".ljust(60, b"\0") + b"\x40\0\0\0PE\0\0\x64\x86",
            deploy.WINDOW_ELF: b"\x7fELF\x02\x01\x01".ljust(16, b"\0") + b"\x03\0\x3e\0" + bytes(44),
        }
        lib = self.root / deploy.LIB
        self.stock = lib / "dxvk" / deploy.DXMT
        write(self.stock, b"stock")
        write(lib / deploy.PULSE, b"stock pulse")
        self.config = dict(schema=1, windowProtocol=1, wineMetalSlots=147, baseTool=deploy.TOOL,
                           componentVersion="0.1.0-beta.1",
                           files={name: write(self.upload / name, data) for name, data in files.items()},
                           wineMetalPESHA256=write(lib / deploy.PE / "winemetal.dll", b"metal PE"),
                           wineMetalELFSHA256=write(lib / deploy.ELF / "winemetal.so", b"metal ELF"))
        self.digest = self.manifest()
        names = ("tool/proton", "tool/version", "run-proton-fx", "compatible_profile.py",
                 "fxfg_guest_deploy.py", "fxfg_steam_session.py", "fxfg_guest_launch.py",
                 "fxfg_guest_endpoint.py", "fxfg_guest_runtime_pair.py", "fxfg_guest_seqpacket.py",
                 "fxfg_guest_focus.py")
        for name in names:
            write(self.root / name, name.encode())
        pins = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.root.rglob("*") if p.is_file()}
        receipt = dict(schema=2, tool=deploy.TOOL, sha256=pins)
        write(self.root / ".proton-fx-compatible.json", json.dumps(receipt).encode())

    def manifest(self):
        return write(self.upload / "compatibility.json", json.dumps(self.config).encode())

    def invoke(self, verb, *args):
        upload = [str(self.upload)] if verb == "prepare" else []
        return deploy.main([verb, *upload, BOOT, self.digest, *args])

    def arm(self):
        self.invoke("prepare")
        self.invoke("arm", EPOCH)

    def test_private_variant_reuse_and_corruption(self):
        result = self.invoke("prepare")
        self.assertEqual(result, dict(boot=BOOT, sha256=self.digest, files=self.config["files"]))
        variant, = self.cache.iterdir()
        installed = variant / deploy.LIB / "dxvk" / deploy.DXMT
        self.assertEqual(installed.read_bytes(), b"new DXMT")
        self.assertEqual(self.stock.read_bytes(), b"stock")
        self.assertEqual((self.root / deploy.LIB / deploy.PULSE).read_bytes(), b"stock pulse")
        with patch.object(shutil, "copytree", side_effect=AssertionError("unexpected recopy")):
            self.assertEqual(self.invoke("prepare"), result)
            shutil.rmtree(self.upload)
            self.assertEqual(self.invoke("check"), result)
        installed.write_bytes(b"partial")
        with self.assertRaises(Refused):
            self.invoke("arm", EPOCH)
        with deploy.claim(self.root, self.data) as missing:
            self.assertIsNone(missing)

    def test_staging_is_private_even_with_group_writable_umask(self):
        old = os.umask(0o002)
        try:
            self.invoke("prepare")
        finally:
            os.umask(old)
        dest, = self.cache.iterdir()
        for role in deploy.ROLES | {"compatibility.json"}:
            self.assertEqual((dest / "Guest" / role).stat().st_mode & 0o022, 0)

    def test_partial_copy_preserves_last_good_variant(self):
        good = self.invoke("prepare")
        digest = self.digest
        self.config["componentVersion"] = "0.1.0-beta.2"
        self.digest = self.manifest()
        copy = shutil.copyfile

        def fail(src, dst, **options):
            if Path(src).name == "winepulse.so" and Path(src).parent.parent.name == "Guest":
                Path(dst).write_bytes(b"partial")
                raise OSError(errno.ENOSPC, "full")
            return copy(src, dst, **options)

        with patch.object(shutil, "copyfile", fail), self.assertRaises(OSError) as error:
            self.invoke("prepare")
        self.assertEqual(error.exception.errno, errno.ENOSPC)
        self.assertEqual(len(list(self.cache.iterdir())), 1)
        self.assertEqual(self.stock.read_bytes(), b"stock")
        self.digest = digest
        self.assertEqual(self.invoke("check"), good)

    def test_invalid_upload_and_incompatible_metal(self):
        pulse = self.upload / deploy.PULSE
        pulse.write_bytes(b"truncated")
        with self.assertRaises(Refused):
            self.invoke("prepare")
        pulse.write_bytes(b"new pulse")
        self.config["wineMetalELFSHA256"] = "f" * 64
        self.digest = self.manifest()
        with self.assertRaises(Refused):
            self.invoke("prepare")
        self.assertFalse(list(self.cache.iterdir()))

    def test_failed_ticket_flush_does_not_arm(self):
        self.invoke("prepare")
        with patch.object(os, "fsync", side_effect=[None, OSError(errno.ENOSPC, "full")]), self.assertRaises(OSError):
            self.invoke("arm", EPOCH)
        with deploy.claim(self.root, self.data) as missing:
            self.assertIsNone(missing)
        self.assertEqual(self.invoke("witness", EPOCH), {})

    def test_changed_wrapper_after_arm_refuses_claim(self):
        self.arm()
        (self.root / "run-proton-fx").write_bytes(b"unmatched wrapper")
        with self.assertRaises(Refused), deploy.claim(self.root, self.data):
            self.fail("changed tool admitted")
        self.assertEqual(self.stock.read_bytes(), b"stock")

    def test_disarm_requires_same_session(self):
        self.arm()
        with self.assertRaises(Refused):
            self.invoke("disarm", "cd" * 32)
        self.invoke("disarm", EPOCH)
        with deploy.claim(self.root, self.data) as missing:
            self.assertIsNone(missing)

    def test_stale_ticket_consumed(self):
        self.arm()
        self.clock += 90
        with self.assertRaises(Refused), deploy.claim(self.root, self.data):
            self.fail("expired ticket admitted")
        with deploy.claim(self.root, self.data) as missing:
            self.assertIsNone(missing)
        self.invoke("arm", EPOCH)
        deploy.BOOT.write_text("other boot")
        with self.assertRaises(Refused), deploy.claim(self.root, self.data):
            self.fail("foreign boot admitted")

    def test_claim_exclusive_and_bound_to_tool_lifetime(self):
        self.arm()
        with deploy.claim(self.root, self.data) as session:
            self.assertEqual(session.pair.pe, (self.upload / deploy.WINDOW_PE).read_bytes())
            self.assertEqual(session.binding, session.current_binding())
            with self.assertRaises(BlockingIOError):
                self.invoke("arm", "cd" * 32)
            session.proton.rename(session.proton.with_suffix(".old"))
            session.proton.write_bytes(b"replacement")
            self.assertNotEqual(session.binding, session.current_binding())
        with deploy.claim(self.root, self.data) as missing:
            self.assertIsNone(missing)

    def test_fresh_window_witness_matches_hmac_and_expires(self):
        self.arm()
        event = WindowEvent(1, 72, 83, 42, 10, 11)
        focus = FocusedGame(BOOT, 83, 677, 177)
        with deploy.claim(self.root, self.data) as session:
            with self.assertRaises(Refused):
                session.publish(event, FocusedGame(BOOT, 84, 677, 177))
            session.publish(event, focus)
            message = b"FXFGW72\x01" + b"".join(i.to_bytes(8, "big") for i in (42, 10, 11))
            expected = hmac.new(bytes.fromhex(EPOCH), message, "sha256").hexdigest()
            self.assertEqual(self.invoke("witness", EPOCH),
                             dict(schema=1, boot=BOOT, sha256=self.digest, pid=677, start=177,
                                  xid=83, hwnd=42, sequence=1, tag=expected))
            self.clock += 1
            self.assertEqual(self.invoke("witness", EPOCH), {})
            session.publish(event, focus)
        self.assertEqual(self.invoke("witness", EPOCH), {})

    def test_maps_match_device_inode_and_bytes(self):
        self.arm()
        with deploy.claim(self.root, self.data) as session:
            lib = session.dest / deploy.LIB
            companion = self.runtime / "companion"
            for role in (deploy.WINDOW_PE, deploy.WINDOW_ELF):
                write(companion / Path(role).name, (self.upload / role).read_bytes())
            dxgi = lib / "dxvk" / deploy.PE / "dxgi.dll"
            pin = write(dxgi, b"signed DXGI")
            fixture = patch.dict(deploy.RENDERER, {"dxgi.dll": pin})
            fixture.start()
            self.addCleanup(fixture.stop)
            paths = [lib / "dxvk" / deploy.DXMT, lib / deploy.PULSE, dxgi,
                     companion / "fxfg_window_v1.dll", companion / "fxfg_window_v1.so",
                     lib / deploy.PE / "winemetal.dll", lib / deploy.ELF / "winemetal.so"]

            def row(path):
                info = path.stat()
                dev = f"{os.major(info.st_dev):02x}:{os.minor(info.st_dev):02x}"
                return f"1000-2000 r-xp 0 {dev} {info.st_ino} /container mount/{path.name}"

            def verify(rows):
                with patch.object(deploy, "open", create=True, return_value=io.StringIO("\n".join(rows))) as maps:
                    result = session.verify_loaded(677, companion)
                    maps.assert_called_once_with("/proc/677/maps")
                    return result

            rows = list(map(row, paths))
            self.assertTrue(verify(rows + [rows[0]]))
            self.assertFalse(verify([r for r in rows if not r.endswith("/dxgi.dll")]))
            dxgi.write_bytes(b"wrong DXGI")
            self.assertFalse(verify(rows))
            dxgi.write_bytes(b"signed DXGI")
            self.assertFalse(verify(rows[1:]))
            self.assertFalse(verify([row(self.stock)] + rows[1:]))
            self.assertFalse(verify(rows + [row(self.stock)]))
            self.assertFalse(verify(rows + [rows[0] + " (deleted)"]))
            paths[-1].write_bytes(b"changed in place")
            self.assertFalse(verify(rows))

    def test_legacy_install_prepares_before_one_exchange(self):
        import build_fxfg_entry
        import fxfg_entry as entry
        import zipfile
        archive = self.runtime / "dispatch.pyz"
        build_fxfg_entry.build(archive)
        with zipfile.ZipFile(archive) as z:
            entries = {k: z.read(k) for k in z.namelist() if k not in ("__main__.py", "fxfg-compatible-beta1.json", "fxfg_compatible.py")}
        receipt = self.root / entry.RECEIPT
        info = json.loads(receipt.read_bytes())
        info["version"] = "0.3.2"
        for name in entries.keys() - {"run-proton-fx"}:
            (self.root / name).unlink()
            del info["sha256"][name]
        receipt.write_text(json.dumps(info))
        old = receipt.read_bytes()
        pins = {name: info["sha256"][name] for name in entry.STOCK}

        # This test isolates exchange timing. Real renderer checks have separate fixtures.
        def invoke():
            with patch.object(entry.beta, "sealed"), patch.object(entry.beta, "verify_base"), patch.object(entry.beta, "assemble"), patch.object(entry.beta, "verify_active"):
                return entry.install(self.root, self.runtime, self.upload, BOOT, self.digest, entries, {"guest": self.config})

        with patch.object(entry, "idle") as idle, patch.object(entry, "exchange") as swap:
            with self.assertRaises(Refused):
                invoke()
            with patch.object(entry, "STOCK", pins):
                idle.side_effect = [None, Refused("became busy")]
                with self.assertRaises(Refused):
                    invoke()
                swap.assert_not_called()
                self.assertEqual(receipt.read_bytes(), old)
                idle.side_effect = None
                result = invoke()
                swap.assert_called_once()
                root, candidate = swap.call_args.args
                self.assertEqual(result["sha256"], self.digest)
                self.assertEqual(root, self.root)
                self.assertEqual(receipt.read_bytes(), old)
                self.assertEqual((root / "run-proton-fx").read_bytes(), b"run-proton-fx")
                self.assertTrue(deploy.source_id(candidate))
                self.assertEqual((candidate / "run-proton-fx").read_bytes(), entries["run-proton-fx"])
