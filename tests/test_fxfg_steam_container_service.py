import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_steam_container_service import bind_owner, ServiceRefused


class ServiceTests(unittest.TestCase):
    def test_unique_existing_app_service_in_exact_container(self):
        answers = iter([":1.28", ":1.28"])
        metadata = (92, 1000, ("mnt:[12]", "net:[14]", "user:[15]"), "aarch64-linux-gnu-srt-launcher-service")
        info = bind_owner(1000, metadata[2], lookup_owner=lambda: next(answers),
                          lookup_pid=lambda owner: 55, process=lambda pid: metadata)
        self.assertEqual((info.owner, info.pid, info.start), (":1.28", 55, 92))

    def test_refuses_replaced_owner_foreign_namespace_or_executable(self):
        ns = ("mnt:[12]", "net:[14]", "user:[15]")
        for owners, metadata in (
            ([":1.28", ":1.29"], (92, 1000, ns, "aarch64-linux-gnu-srt-launcher-service")),
            ([":1.28", ":1.28"], (92, 1000, ("mnt:[17]", *ns[1:]), "aarch64-linux-gnu-srt-launcher-service")),
            ([":1.28", ":1.28"], (92, 1000, ns, "random")),
        ):
            with self.subTest(owners=owners, meta=metadata), self.assertRaises(ServiceRefused):
                answers = iter(owners)
                bind_owner(1000, ns, lookup_owner=lambda: next(answers),
                           lookup_pid=lambda owner: 55, process=lambda pid: metadata)
