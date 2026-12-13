import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compatible_exit_trace import analyze


class ExitTrace(unittest.TestCase):
    def test_join(self):
        trace = ["201.110:0154:0520:trace:seh:dispatch_exception code=c0000005 flags=0",
                 "201.110:0154:0520:trace:seh:dispatch_exception  info[0]=0000000000000008",
                 "201.110:0154:0520:warn:seh:virtual_unwind backtrace: PartyWin.dll"]
        crash = "202.063:0154:0520:err:seh:NtRaiseException Unhandled exception code c0000409 flags 1"
        self.assertEqual(analyze(trace)["normal_exit"], "unverified")
        result = analyze(trace + [crash, "exit code 0"])
        self.assertEqual(result["normal_exit"], "failed")
        av = result["unhandled"][0]["preceding_av"]
        self.assertEqual(av["parameters"], {"0": "0x8"})
        self.assertEqual(av["stack"], ["PartyWin.dll"])
        for other in (crash.replace("0520", "0524"), crash.replace("202.", "204.")):
            self.assertNotIn("preceding_av", analyze(trace + [other])["unhandled"][0])
