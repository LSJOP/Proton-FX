"""Separate local FX layer contract. No vendor payload or signing identity."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_fxfg_entry
import fxfg_compatible as beta
import fxfg_entry
from fxfg_guest_seqpacket import Refused


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CompatibleBeta(unittest.TestCase):
    def test_archive_binds_local_winemetal_and_guest(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "dispatch.pyz"
            build_fxfg_entry.build(archive)
            lock = beta.contract(archive)
            self.assertEqual(lock["version"], "0.3.3-beta.1")
            self.assertEqual(len(lock["layer"]), 5)
            for path, key in (("x86_64-windows/winemetal.dll", "wineMetalPESHA256"),
                              ("x86_64-unix/winemetal.so", "wineMetalELFSHA256")):
                self.assertEqual(lock["layer"][path]["source"], lock["guest"][key])
                self.assertNotIn(path, lock["guest"]["files"])

    def test_only_proven_sibling_wine_can_be_idle(self):
        folder = str(Path(tempfile.gettempdir()).resolve() / "compatibilitytools.d") + "/"
        path = folder + "sibling/files/lib/wine/x86_64-unix/"
        maps = "\n".join("1-2 r-xp 0 00:00 1 " + path + name for name in ("wine", "ntdll.so"))
        self.assertTrue(fxfg_entry.unrelated_wine(maps))
        for case in ("", maps.splitlines()[0], maps + " (deleted)",
                     maps.replace("sibling", "other", 1),
                     maps.replace("sibling", "proton-fx-compatible-reclaim"),
                     maps + "\n1-2 r-xp 0 00:00 2 " + folder + "proton-fx-compatible-reclaim/tool/test"):
            self.assertFalse(fxfg_entry.unrelated_wine(case))

    def test_exact_marker_and_both_digests(self):
        with tempfile.TemporaryDirectory() as temp:
            layer = Path(temp).resolve()
            path = layer / "d3d11.dll"
            source = bytes(64) + b"Wine builtin DLL" + b"code"
            expected = bytes(80) + b"code"
            pins = dict(source=sha(source), installed=sha(expected))
            lock = {"layer": {path.name: pins}}
            path.write_bytes(source)
            self.assertEqual(list(beta.renderer(layer, lock)), [
                (str(beta.LIB / "dxvk/d3d11.dll"), expected, sha(expected))])
            path.write_bytes(expected)
            with self.assertRaises(Refused):
                list(beta.renderer(layer, lock))
            pins["source"] = sha(expected)
            with self.assertRaises(Refused):
                list(beta.renderer(layer, lock))
            path.write_bytes(source)
            pins.update(source=sha(source), installed=sha(source))
            with self.assertRaises(Refused):
                list(beta.renderer(layer, lock))

    def test_rewritten_local_receipt_is_not_authority(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            pins = {"tool/proton": sha(b"original")}
            lock = dict(version="0.3.3-beta.1", installedInventorySHA256=beta.inventory(pins),
                        baseInventorySHA256={"stable": beta.inventory(pins)}, layer={})
            (root / "tool").mkdir()
            (root / "tool/proton").write_bytes(b"changed")
            for digest in (sha(b"original"), sha(b"changed")):
                pins["tool/proton"] = digest
                (root / ".proton-fx-compatible.json").write_text(json.dumps(dict(version=lock["version"], sha256=pins)))
                with self.assertRaises(Refused):
                    beta.verify_active(root, {}, lock, root)
                with self.assertRaises(Refused):
                    beta.verify_base(root, pins, lock)
