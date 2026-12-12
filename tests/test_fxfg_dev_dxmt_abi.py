"""Offline shape and rejection tests; never load a Windows or Guest binary."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_fxfg_dev_dxmt_abi import DEV_PATH, verify


MACHINE = "Machine: IMAGE_FILE_MACHINE_AMD64\n"
STAMP = "TimeDateStamp: 1970-01-01 00:00:00 (0x0)\n"
CLIENT = "Machine: Advanced Micro Devices X86-64\n50: 000000000000c180 1176 OBJECT GLOBAL DEFAULT 24 __wine_unix_call_funcs\n"
IMPORT = "Import {\n  Name: winemetal.dll\n  Symbol: MTLCommandBuffer_status (42)\n}\n"


def export(index, name):
    return f"Export {{\n  Ordinal: {index}\n  Name: {name}\n  RVA: 0x1288\n}}\n"


STOCK = MACHINE + export(22, "D3D11CreateDevice") + export(23, "D3D11CreateDeviceAndSwapChain")
VENDOR = MACHINE + export(100, "MTLCommandBuffer_status")


def blob():
    result = bytearray(160)
    result[:2] = b"MZ"
    struct.pack_into("<I", result, 60, 120)
    result[64:80] = b"Wine builtin DLL"
    result[120:126] = b"PE\x00\x00\x64\x86"
    return bytes(result) + DEV_PATH.encode("utf-16le")


class ABIContract(unittest.TestCase):
    def test_exact_public_surface(self):
        proof = verify(blob(), STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT)
        self.assertEqual(proof["candidate_public_exports"], 2)
        self.assertEqual(proof["candidate_winemetal_imports_satisfied"], 1)

    def test_rejects_changed_ordinal_or_provider(self):
        with self.assertRaisesRegex(ValueError, "export/ordinal"):
            verify(blob(), STOCK.replace("22", "24") + STAMP + IMPORT, STOCK, VENDOR, CLIENT)
        with self.assertRaisesRegex(ValueError, "missing named imports"):
            verify(blob(), STOCK + STAMP + IMPORT, STOCK, VENDOR.replace("_status", "_stop"), CLIENT)
        with self.assertRaisesRegex(ValueError, "not x86-64 ABI 1/147"):
            verify(blob(), STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT.replace("1176", "1168"))

    def test_rejects_other_path_or_nonreproducible_timestamp(self):
        with self.assertRaisesRegex(ValueError, "pin one"):
            verify(blob() + DEV_PATH.encode("utf-16le"), STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT)
        with self.assertRaisesRegex(ValueError, "timestamp"):
            verify(blob(), STOCK + IMPORT, STOCK, VENDOR, CLIENT)


    def test_session_does_not_consume_the_dev_path(self):
        intro = blob().removesuffix(DEV_PATH.encode("utf-16le"))
        hints = b"".join(name.encode("utf-16le") for name in
                         ("FXFG_WINDOW_DOS_DRIVE_V1", "FXFG_WINDOW_SESSION_V1", "FXFG_WINDOW_UID_V1"))
        self.assertTrue(verify(intro + hints, STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT, mode="session"))
        native = intro[:64] + bytes(16) + intro[80:] + hints
        self.assertTrue(verify(native, STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT, mode="session-native"))
        with self.assertRaisesRegex(ValueError, "normalized"):
            verify(intro + hints, STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT, mode="session-native")
        with self.assertRaisesRegex(ValueError, "not a Wine builtin"):
            verify(native, STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT, mode="session")
        for changed in (blob() + hints, intro + hints[:-2]):
            with self.assertRaisesRegex(ValueError, "no DEV path"):
                verify(changed, STOCK + STAMP + IMPORT, STOCK, VENDOR, CLIENT, mode="session")


if __name__ == "__main__":
    unittest.main()
