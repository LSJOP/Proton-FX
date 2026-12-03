from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import observe_compatible_exit as observer


class WaitStateTests(unittest.TestCase):
    def test_translated_server_matches_the_tool_mapping(self):
        with TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            tool = home / "compatibilitytools.d" / observer.TOOL_ID
            tool.mkdir(parents=True)
            proc = home / "proc"
            for pid, name, mapped in (
                (10, "exe", tool / "tool/files/bin/wineserver"),
                (11, "exe", home / "another-tool/files/bin/wineserver"),
                (12, "helldivers2.exe", tool / "tool" / observer.MODULE),
            ):
                process = proc / str(pid)
                task = process / "task" / str(pid)
                task.mkdir(parents=True)
                stat = f"{pid} ({name}) S" + " 0" * 18 + f" {pid * 100}"
                (process / "stat").write_text(stat)
                (process / "comm").write_text(name)
                (process / "exe").symlink_to("/usr/bin/FEX")
                (process / "maps").write_text(
                    f"1000-2000 r-xp 00003000 00:12 5 /run/host{mapped}\n"
                    "3000-4000 rw-p 00000000 00:00 0\n"
                )
                (task / "stat").write_text(stat)
                (task / "syscall").write_text("98 0x1010 0x80 0x2")
            with patch.object(observer, "PROCESS", proc):
                result = observer.snapshot(home, observer.TOOL_ID)
            self.assertEqual([(p["pid"], p["role"]) for p in result["processes"]],
                             [(10, "wineserver"), (12, "game")])
            self.assertEqual(result["processes"][0]["threads"][0]["futex_location"]["offset"],
                             0x3010)

    def test_memory_reports_attributed_mappings_and_unavailable_reads(self):
        with TemporaryDirectory() as directory:
            process = Path(directory)
            self.assertIsNone(observer.memory(process))
            (process / "smaps").write_text(
                "1000-2000 rw-p 00000000 00:00 0 [anon:wine-vprot]\n"
                "Size: 4 kB\nRss: 4 kB\nPss: 4 kB\nSwapPss: 0 kB\n"
                "2000-4000 r-xp 00000000 00:00 0 [anon:FEXMemJIT]\n"
                "Size: 8 kB\nRss: 4 kB\nPss: 3 kB\nSwapPss: 1 kB\n"
                "5000-6000 rw-p 00000000 00:00 0\n"
                "Size: 4 kB\nRss: 0 kB\nPss: 0 kB\nSwapPss: 4 kB\n"
            )
            result = observer.memory(process)
            self.assertEqual(result["wine_vprot"]["Pss"], 4)
            self.assertEqual(result["fex_jit"]["SwapPss"], 1)
            self.assertEqual(result["unnamed"]["Rss"], 0)
