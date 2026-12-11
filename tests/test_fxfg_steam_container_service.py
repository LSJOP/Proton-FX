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


class ExistingUniqueOwnerTests(unittest.TestCase):
    def test_brackets_unique_connection_and_filters_foreign_scope(self):
        from fxfg_steam_container_service import bind_unique_owner
        ns = ("mnt:[12]", "net:[14]", "user:[15]")
        actor = "aarch64-linux-gnu-srt-launcher-service"
        scope = "/user.slice/app-steam-app553850-123.scope"
        snapshots = iter([":1.2 33 foreign\n:1.28 55 actual\n:1.29 56 foreign\n"] * 2)
        meta = {33: (92, 1000, ns, "other"), 55: (93, 1000, ns, actor),
                56: (94, 1000, ns, actor)}
        result = bind_unique_owner(1000, ns, scope, list_owners=lambda: next(snapshots),
                                   lookup_pid=lambda owner: 55, process=meta.get,
                                   scope_of=lambda pid: scope if pid == 55 else scope+"-different")
        self.assertEqual((result.owner, result.pid, result.start), (":1.28", 55, 93))

    def test_refuses_ambiguous_restarted_or_reassigned_connection(self):
        from fxfg_steam_container_service import bind_unique_owner
        ns = ("mnt:[12]", "net:[14]", "user:[15]")
        scope = "/user.slice/app-steam-app553850-123.scope"
        meta = (93, 1000, ns, "aarch64-linux-gnu-srt-launcher-service")
        for first, last, pids in (
            (":1.28 55\n:1.29 55\n", ":1.28 55\n", [55, 55]),
            (":1.28 55\n", ":1.28 55\n:1.29 56\n", [55, 55]),
            (":1.28 55\n", ":1.29 55\n", [55, 55]),
            (":1.28 55\n", ":1.28 55\n", [55, 56]),
        ):
            with self.subTest(first=first, last=last, pids=pids), self.assertRaises(ServiceRefused):
                snapshots, answers = iter([first, last]), iter(pids)
                bind_unique_owner(1000, ns, scope, list_owners=lambda: next(snapshots),
                                  lookup_pid=lambda owner: next(answers), process=lambda pid: meta,
                                  scope_of=lambda pid: scope)
