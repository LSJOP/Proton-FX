import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_fxfg_entry
import fxfg_beta9_layer as layer
import fxfg_bridge_metrics as metrics
from fxfg_guest_seqpacket import Refused
import stage_beta9_fxfg as stage


class DevLayer(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            stock, dev = (Path(folder) / name for name in ("stock", "dev"))
            build_fxfg_entry.build(stock)
            build_fxfg_entry.build(dev, beta9=True)
            self.assertEqual(hashlib.sha256(stock.read_bytes()).hexdigest(), stage.PINS["Guest/dispatch.pyz"])
            with ZipFile(stock) as a, ZipFile(dev) as b:
                self.assertEqual(a.namelist(), b.namelist())
                self.assertEqual([n for n in a.namelist() if a.read(n) != b.read(n)], ["__main__.py"])

    def test_stage_never_replaces_a_modified_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder).resolve()
            dest = source / "dev"
            with patch.object(stage, "PINS", {"example": hashlib.sha256(b"verified").hexdigest()}):
                (source / "example").write_bytes(b"verified")
                stage.stage(source, dest)
                stage.stage(source, dest)
                (dest / "example").write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    stage.stage(source, dest)
                self.assertEqual((dest / "example").read_bytes(), b"changed")

    def test_independent_layer_and_installed_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            name = "x86_64-unix/winemetal.so"
            relative = str(layer.guest.LIB / name)
            pin = hashlib.sha256(b"retained").hexdigest()
            pins = {relative: pin}
            lock = dict(version="fixture", installedInventorySHA256=layer.beta.inventory(pins),
                        layer={name: dict(installed=pin)})
            (root / ".proton-fx-compatible.json").write_text(json.dumps(dict(version="fixture", sha256=pins)))
            for path, data in ((root / relative, b"retained"), (root / name, b"sealed")):
                path.parent.mkdir(parents=True)
                path.write_bytes(data)
            with patch.object(layer, "SOURCES", {name: hashlib.sha256(b"sealed").hexdigest()}):
                layer.verify_retained(root, lock, root, {})
                for path in (root / relative, root / name):
                    old = path.read_bytes()
                    path.write_bytes(b"bad")
                    with self.assertRaises(Refused):
                        layer.verify_retained(root, lock, root, {})
                    path.write_bytes(old)

    def test_display_dedup_and_loss(self):
        target = dict(layer=1, session_attach_tag="tag", visible=True, foreground=True,
                      drawable_width=1920, drawable_height=1080)
        rows = []
        for i in range(6):
            frames = [dict(kind=k, time=1.1+i/4, layer=1, frame=i+1) for k in ("render","real","generated")]
            batch = dict(layers=[target], opened_at=1+i/4, closed_at=1+(i+1)/4,
                         sequence=i+1, loss=0, frames=frames)
            rows.append(dict(worker_pid=123, worker_nonce="nonce", requested=True,
                             target_admitted=True, wmtr_session_receipts=batch))
        key = (123, "nonce", 1, "tag")
        regular, metal = metrics.summarize(rows, 1, 1, True, key)
        self.assertEqual(regular["presented_fps"], 4)
        self.assertEqual(metal["generated_presented_count"], 4)
        with self.assertRaises(ValueError):
            metrics.summarize(rows[1:], 1, 1, True, key)
        batch["loss"] = 1
        with self.assertRaises(ValueError):
            metrics.summarize(rows, 1, 1, True, key)
