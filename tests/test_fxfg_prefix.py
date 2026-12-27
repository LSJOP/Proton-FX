"""Real file transactions in a temporary managed title, never a user Prefix."""
import fcntl
import hashlib
import json
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fxfg_guest_deploy as guest
import fxfg_provision as provision
sys.path.pop(0)


def pin(content):
    return hashlib.sha256(content).hexdigest()


class Prefix(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.steam = Path(temp.name).resolve()
        self.tool = self.steam / "compatibilitytools.d" / guest.TOOL
        self.data = self.steam / guest.TITLE_DATA
        self.dll = self.data / guest.SYSTEM32
        self.metal = self.dll / "winemetal.dll"
        self.tool.mkdir(parents=True)
        self.data.mkdir(parents=True)
        self.payloads = {}
        self.pins = {}
        for name in guest.RENDERER:
            arch = guest.ELF if name.endswith(".so") else guest.PE
            folder = arch if name.startswith("winemetal.") else "dxvk/" + arch
            path = self.tool / guest.LIB / folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = ("payload " + name).encode()
            path.write_bytes(payload)
            self.pins[name] = pin(payload)
            if name.endswith(".dll"):
                self.payloads[name] = payload
        script = b'CURRENT_PREFIX_VERSION="11.0-100"\n'
        (self.tool / "tool/proton").write_bytes(script)
        fixture = patch.multiple(guest, PROTON=pin(script), RENDERER=self.pins, FXFG_D3D11=pin(b"fxfg"))
        fixture.start()
        self.addCleanup(fixture.stop)

    def create(self):
        self.dll.mkdir(parents=True, exist_ok=True)
        (self.data / "tracked_files").write_text("".join(
            f"drive_c/windows/system32/{name}\n" for name in self.payloads))
        (self.data / "version").write_text("11.0-100\n")
        for name, payload in self.payloads.items():
            if name != self.metal.name:
                (self.dll / name).write_bytes(payload)

    def repair(self, **options):
        return guest.reconcile_prefix(self.tool, self.data, repair=True, **options)

    def test_fresh_and_rebuilt_before_final_check(self):
        self.assertEqual(guest.reconcile_prefix(self.tool, self.data), "pending")
        self.assertFalse(self.dll.exists())
        initialize = Mock(side_effect=self.create)
        guest.prepare_launch_prefix(self.tool, self.data, initialize)
        initialize.assert_called_once_with()
        self.assertEqual(self.metal.read_bytes(), self.payloads[self.metal.name])
        (self.data / "version").write_text("10.0-1")
        self.metal.unlink()
        guest.prepare_launch_prefix(self.tool, self.data, initialize)
        self.assertEqual(initialize.call_count, 2)
        self.assertEqual(self.metal.read_bytes(), self.payloads[self.metal.name])

    def test_existing_prefix_missing_metal_and_no_reinstall(self):
        self.create()
        with self.assertRaises(guest.Refused):
            guest.reconcile_prefix(self.tool, self.data)
        self.assertFalse(self.metal.exists())
        self.assertEqual(self.repair(), "repaired")
        self.assertEqual(self.metal.read_bytes(), self.payloads[self.metal.name])
        (self.dll / "d3d11.dll").write_bytes(b"fxfg")
        before = {p: p.stat().st_ino for p in self.dll.iterdir()}
        initialize = Mock()
        guest.prepare_launch_prefix(self.tool, self.data, initialize)
        initialize.assert_not_called()
        self.assertEqual(self.repair(), "ready")
        self.assertEqual(before, {p: p.stat().st_ino for p in self.dll.iterdir()})

    def test_proton_native_permissions_and_verified_builtin_link_reused(self):
        self.create()
        self.metal.symlink_to(self.tool / guest.LIB / guest.PE / self.metal.name)
        (self.dll / "dxgi.dll").chmod(0o664)
        self.assertEqual(self.repair(), "ready")
        self.assertTrue(self.metal.is_symlink())
        (self.tool / ".proton-fx-compatible.json").write_bytes(b"receipt")
        # Use only the fixture's own cache.
        with tempfile.TemporaryDirectory(dir=self.steam) as tmp:
            steam = Path(tmp) / "Steam"
            tool = steam / "compatibilitytools.d" / guest.TOOL
            tool.parent.mkdir(parents=True)
            self.tool.rename(tool)
            cache = steam.parent / "proton-fx/fxfg"
            variant = cache / (pin(b"receipt") + "-" + pin(b"guest"))
            leaf = variant / guest.LIB / guest.PE / self.metal.name
            leaf.parent.mkdir(parents=True)
            leaf.write_bytes(self.payloads[self.metal.name])
            self.metal.unlink()
            self.metal.symlink_to(leaf)
            self.assertTrue(guest.managed_metal_link(tool, self.metal))
            leaf.write_bytes(b"damaged")
            self.assertFalse(guest.managed_metal_link(tool, self.metal))

    def test_bad_sources_and_unmanaged_leaf_refused(self):
        self.create()
        (self.data / "tracked_files").write_text("foreign\n")
        with self.assertRaises(guest.Refused):
            self.repair()
        self.create()
        (self.tool / guest.LIB / guest.ELF / "winemetal.so").write_bytes(b"other")
        with self.assertRaises(guest.Refused):
            self.repair()
        self.assertFalse(self.metal.exists())

    def test_damaged_dll_and_old_link_never_write_through(self):
        self.create()
        other = self.steam / "old-tool.dll"
        other.write_bytes(b"unrelated")
        self.metal.symlink_to(other)
        (self.dll / "dxgi.dll").write_bytes(b"partial")
        (self.dll / "d3d11.dll").write_bytes(b"")
        (self.dll / "d3d10core.dll").unlink()
        self.assertEqual(self.repair(), "repaired")
        self.assertFalse(self.metal.is_symlink())
        self.assertEqual(other.read_bytes(), b"unrelated")
        self.assertEqual({p.name: p.read_bytes() for p in self.dll.iterdir()}, self.payloads)

    def test_restore_every_leaf_after_failed_postcopy_verification(self):
        self.create()
        link = self.dll / "dxgi.dll"
        link.unlink()
        link.symlink_to("dangling")
        (self.dll / "d3d11.dll").write_bytes(b"old")
        save = self.data / "pfx/user.reg"
        save.write_text("keep")
        inspect = guest.prefix_repairs

        def fail_final(root, data, sources):
            changes = inspect(root, data, sources)
            if not changes:
                self.assertEqual({p.name: p.read_bytes() for p in self.dll.glob("*.dll")}, self.payloads)
                raise guest.Refused("lost binding")
            return changes

        with patch.object(guest, "prefix_repairs", side_effect=fail_final), self.assertRaises(guest.PrefixError):
            self.repair()
        self.assertEqual(link.readlink(), Path("dangling"))
        self.assertEqual((self.dll / "d3d11.dll").read_bytes(), b"old")
        self.assertFalse(self.metal.exists())
        self.assertEqual(save.read_text(), "keep")
        self.assertFalse(list(self.dll.glob(".proton-fx-*")))

    def test_prefix_fault_rolls_back_exchanged_tool_and_replaced_dll(self):
        self.create()
        dxgi = self.dll / "dxgi.dll"
        dxgi.write_bytes(b"partial")
        prior = self.tool.stat().st_ino
        candidate = self.steam / "candidate"
        shutil.copytree(self.tool, candidate, symlinks=True)

        def exchange(active, staged):
            # Exercise the actual installer undo callback on macOS as well.
            parked = self.steam / "parked"
            active.rename(parked)
            staged.rename(active)
            parked.rename(staged)

        replace = Path.replace

        def fail_dxgi(source, destination):
            if destination == dxgi and source.name == "dxgi.dll":
                self.assertTrue(self.metal.is_file())
                raise OSError("injected mid-repair failure")
            return replace(source, destination)

        with patch.object(provision.entry, "exchange", side_effect=exchange) as swap, \
                patch.object(Path, "replace", fail_dxgi), self.assertRaises(guest.PrefixError):
            provision.replace_checked(self.tool, candidate, prior, self.repair)
        self.assertEqual(swap.call_count, 2)
        self.assertEqual(self.tool.stat().st_ino, prior)
        self.assertFalse(self.metal.exists())
        self.assertEqual(dxgi.read_bytes(), b"partial")

    def test_prefix_error_classification_and_unsafe_metadata(self):
        self.create()
        (self.data / "version").unlink()
        (self.data / "version").symlink_to(self.tool / "tool/proton")
        init = Mock()
        with self.assertRaises(guest.Refused):
            guest.prepare_launch_prefix(self.tool, self.data, init)
        init.assert_not_called()
        with patch.object(provision, "main", side_effect=guest.PrefixError("private")):
            with self.assertRaises(SystemExit) as error:
                provision.dispatch()
            self.assertEqual(error.exception.code, 73)
        with patch.object(provision, "main", side_effect=guest.Refused("tool")):
            with self.assertRaises(guest.Refused):
                provision.dispatch()

    def test_foreign_directory_busy_prefix_and_running_title_refused(self):
        self.create()
        with self.assertRaises(guest.Refused):
            guest.reconcile_prefix(self.tool, self.data.with_name("553850"), repair=True)
        with (self.data / "pfx.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaises(guest.PrefixError) as error:
                self.repair()
            self.assertIsInstance(error.exception.__cause__, BlockingIOError)
        with patch.object(guest, "title_idle", side_effect=guest.Refused()):
            with self.assertRaises(guest.Refused):
                self.repair()
        real = self.steam / "JE"
        self.dll.rename(real)
        self.dll.symlink_to(real)
        with self.assertRaises(guest.Refused):
            self.repair()
        self.assertFalse((real / self.metal.name).exists())


class PinnedInputs(unittest.TestCase):
    def test_entry_sources_match_signed_inventory(self):
        lock = json.loads((ROOT / "manifests/fxfg-compatible-beta1.json").read_bytes())
        self.assertEqual(guest.RENDERER, {Path(path).name: item["installed"] for path, item in lock["layer"].items()})
        self.assertEqual(guest.FXFG_D3D11, lock["guest"]["files"][guest.DXMT])
        self.assertEqual(guest.PROTON, provision.entry.STOCK["tool/proton"])

    def test_old_beta_is_migration_input_only(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base).resolve()
            receipt = root / provision.entry.RECEIPT
            info = dict(schema=2, tool=guest.TOOL, version="0.3.3-beta.1", sha256={})
            receipt.write_text(json.dumps(info))
            lock = dict(version="0.3.3-beta.2", installedInventorySHA256="0" * 64, baseInventorySHA256={})
            with patch.object(provision.beta, "inventory", return_value=provision.BETA10_INVENTORY):
                self.assertEqual(provision.snapshot(root, lock)[-1], receipt.read_bytes())
                with self.assertRaises(guest.Refused):
                    provision.check_install(None, lock, root, {})
                info["version"] = "0.3.3-beta.2"
                receipt.write_text(json.dumps(info))
                with self.assertRaises(guest.Refused):
                    provision.snapshot(root, lock)
