from dataclasses import replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_session import EvidenceWindow, Feedback
from fxfg_session_transport import GuestExit, SessionTransport
from fxfg_window_binding import GuestWitness, LayerWitness


class TransportTests(unittest.TestCase):
    def sample(self, transport):
        source = GuestWitness(10, "boot", "wine", 553850, 553850, 33, 33,
                              100, 200, 123, 345, True, True)
        layer = LayerWitness(10.8, 17, 345, 7, 8, True, True, True)
        identity = transport.bind(source, replace(source, observed_at=12), [layer])
        self.assertIsNotNone(identity)
        window = EvidenceWindow(identity, 10.25, 11.75, True, True, True, False, True, True)
        return window, [Feedback(identity, 1, "real", 11), Feedback(identity, 1, "render", 10.75)]

    def test_atomic_exit_record_requires_exact_process_and_positive_feedback(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            rates, gate = pipe.submit(*self.sample(pipe))
            self.assertFalse(gate)
            self.assertIsNotNone(rates["final_presented_fps"])
            self.assertTrue(pipe.exit(GuestExit("boot", 100, 200, "exit", 12)))
            summary = json.loads((root / "last-game.json").read_text())
            self.assertEqual(summary["fps_scope"], "verified_game_stream")
            self.assertEqual(summary["generated_presented_fps"], 0)
            self.assertFalse(pipe.exit(GuestExit("boot", 100, 200, "exit", 12)))

    def test_core_exit_is_independent_of_optional_statistics(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            pipe.submit(*self.sample(pipe))
            self.assertTrue(pipe.confirm_exit(GuestExit("boot", 100, 200, "exit", 12)))
            self.assertFalse(pipe.confirm_exit(GuestExit("boot", 100, 200, "exit", 12)))
            self.assertFalse((root / "last-game.json").exists())
            wrong = SessionTransport(root, worker_pid=17)
            wrong.submit(*self.sample(wrong))
            self.assertFalse(wrong.confirm_exit(GuestExit("boot", 100, 201, "exit", 12)))

    def test_stale_bracket_or_other_stream_never_emits(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            transport = SessionTransport(root, worker_pid=17)
            window, data = self.sample(transport)
            for rejected, receipts in [
                (replace(window, end=12.1), data),
                (window, [replace(data[0], identity=replace(window.identity, layer_stream=8))]),
            ]:
                rates, gate = transport.submit(rejected, receipts)
                self.assertTrue(all(value is None for value in rates.values()))
                self.assertFalse(gate)
            self.assertFalse(transport.exit(GuestExit("boot", 100, 200, "exit", 12)))
            self.assertFalse((root / "last-game.json").exists())

    def test_worker_batches_feed_real_transport_but_not_identity(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            window, _ = self.sample(pipe)
            def batch(sequence, opened, closed, frames):
                return {"scope": "unqualified_wmtr_receipts", "sequence": sequence, "loss": 0,
                        "opened_at": opened, "closed_at": closed, "layers": [{"hwnd": 345, "layer": 7}],
                        "frames": frames}
            left = batch(2, 10, 11, [{"layer": 7, "frame": 1, "kind": "render", "time": 10.7}])
            right = batch(3, 11, 12, [{"layer": 7, "frame": 1, "kind": "real", "time": 11.1},
                                       {"layer": 9, "frame": 1, "kind": "generated", "time": 11.05}])
            for pid, first, second in [
                (18, left, right),
                (17, left, right | {"sequence": 4}),
                (17, left, right | {"loss": 1}),
                (17, left, right | {"layers": [{"hwnd": 346, "layer": 7}]}),
            ]:
                rates, admitted = pipe.submit_wmtr_batches(window, verified_worker_pid=pid, snapshots=[first, second])
                self.assertFalse(admitted)
                self.assertIsNone(rates["final_presented_fps"])
            rates, admitted = pipe.submit_wmtr_batches(window, verified_worker_pid=17, snapshots=[left, right])
            self.assertFalse(admitted)
            self.assertAlmostEqual(rates["final_presented_fps"], 1/1.5)
            self.assertEqual(rates["generated_presented_fps"], 0)
            self.assertTrue(pipe.exit(GuestExit("boot", 100, 200, "exit", 12)))

    def test_verified_worker_native_visibility_qualifies_only_inside_guest_witnesses(self):
        with TemporaryDirectory() as p:
            pipe = SessionTransport(Path(p).resolve(), worker_pid=17)
            before = GuestWitness(10, "boot", "wine", 553850, 553850, 33, 33,
                                  100, 200, 123, 345, True, True)
            after = replace(before, observed_at=12)
            layer = {"hwnd": 345, "layer": 7, "observed_at": 10.8,
                     "visible": True, "foreground": True}
            snap = {"scope": "unqualified_wmtr_receipts", "closed_at": 11, "layers": [layer]}
            for pid, data in (
                (18, snap), (17, snap | {"scope": "host_aggregate"}),
                (17, snap | {"layers": [layer, layer | {"layer": 8}]}),
                (17, snap | {"layers": [layer, layer | {"layer": 8, "hwnd": 346, "visible": False}]}),
                (17, snap | {"layers": [layer | {"visible": 1}]}),
                (17, snap | {"layers": [layer | {"foreground": False}]}),
                (17, snap | {"layers": [layer | {"observed_at": 9.9}]}),
                (17, snap | {"layers": [layer | {"observed_at": 11.1}]}),
            ):
                self.assertIsNone(pipe.bind_worker_snapshot(before, after, verified_worker_pid=pid, snapshot=data))
            identity = pipe.bind_worker_snapshot(before, after, verified_worker_pid=17, snapshot=snap)
            self.assertIsNotNone(identity)
            self.assertEqual(identity.layer_stream, 7)
            self.assertEqual(identity.layer_generation, 7)
            window = EvidenceWindow(identity, 10.5, 11.75, True, True, True, False, True, True)
            frame = {"layer": 7, "frame": 8, "kind": "real", "time": 10.7}
            batch = snap | {"sequence": 7, "loss": 0, "opened_at": 10.4, "frames": [frame]}
            second = batch | {"sequence": 8, "opened_at": 11, "closed_at": 11.8,
                              "layers": [layer | {"observed_at": 11.6}], "frames": []}
            for layers in ([layer | {"visible": False}], [layer | {"observed_at": 10.1}],
                           [layer, layer | {"layer": 8}]):
                rates, gate = pipe.submit_wmtr_batches(window, verified_worker_pid=17,
                                                       snapshots=[batch | {"layers": layers}, second])
                self.assertIsNone(rates["final_presented_fps"])
                self.assertFalse(gate)
            rates, gate = pipe.submit_wmtr_batches(window, verified_worker_pid=17, snapshots=[batch, second])
            self.assertIsNotNone(rates["final_presented_fps"])
            self.assertFalse(gate)
            self.assertIsNone(pipe.bind_worker_snapshot(replace(before, focus_app=769), after,
                                                       verified_worker_pid=17, snapshot=snap))

    def test_owned_off_window_builds_rates_from_only_current_status_and_native_callbacks(self):
        with TemporaryDirectory() as p:
            pipe = SessionTransport(Path(p).resolve(), worker_pid=17)
            guest = GuestWitness(10, "boot", "wine", 553850, 553850, 33, 33,
                                 100, 200, 123, 345, True, True)
            template = {"schema": 1, "worker_pid": 17, "vendor_dispatch_abi": 1,
                        "vendor_dispatch_slots": 147, "state": "disabled",
                        "requested": False, "active": False}
            def snapshot(i, start, stop, frames):
                return template | {"wmtr_session_receipts": {
                    "scope": "unqualified_wmtr_receipts", "sequence": i, "loss": 0,
                    "opened_at": start, "closed_at": stop,
                    "layers": [{"hwnd": 345, "layer": 7, "observed_at": stop - .1,
                                "visible": True, "foreground": True}], "frames": frames}}
            a = {"layer": 7, "frame": 1, "kind": "render", "time": 10.3}
            b = {"layer": 7, "frame": 1, "kind": "real", "time": 11.2}
            batches = [snapshot(5, 10.1, 10.8, [a]), snapshot(6, 10.8, 11.6, [b])]
            after = replace(guest, observed_at=11.9)
            for options in (
                {"off_held": False}, {"verified_worker_pid": 18},
                {"statuses": [batches[0], batches[1] | {"requested": True}]},
                {"statuses": [batches[0] | {"active": 0}, batches[1]]},
                {"statuses": [batches[0], batches[1] | {"worker_pid": 18}]},
                {"after": replace(after, observed_at=11.2)},
                {"statuses": [batches[0], snapshot(6, 10.8, 11.6, [b | {"time": 10.2}])]},
            ):
                inputs = dict(before=guest, after=after, off_held=True, verified_worker_pid=17,
                              statuses=batches)
                rates, admission = pipe.submit_owned_off_window(**(inputs | options))
                self.assertFalse(admission)
                self.assertIsNone(rates["final_presented_fps"])
            rates, admission = pipe.submit_owned_off_window(guest, after, off_held=True,
                                                            verified_worker_pid=17, statuses=batches)
            self.assertFalse(admission)
            self.assertAlmostEqual(rates["original_render_fps"], 1/1.5)
            self.assertAlmostEqual(rates["final_presented_fps"], 1/1.5)
            self.assertEqual(rates["generated_presented_fps"], 0)

    def underlying_gate(self, transport):
        for i in range(6):
            at = 10 + 2 * i
            hint = GuestWitness(at, "boot", "wine", 553850, 553850, 33, 33,
                                100, 200, 123, 345, True, True)
            layer = LayerWitness(at + 1, 17, 345, 7, 8, True, True, True)
            identity = transport.bind(hint, replace(hint, observed_at=at + 2), [layer])
            window = EvidenceWindow(identity, at, at + 2, True, True,
                                    True, False, True, True)
            samples = [Feedback(identity, f, kind, at + 1)
                       for kind in ("render", "real") for f in range(1, 42)]
            _, admitted = transport.submit(window, samples)
            self.assertEqual(admitted, i == 5)
        return identity

    def test_admission_is_off_fresh_exact_and_single_use(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            current = self.underlying_gate(pipe)
            token = pipe.current_enable_admission()
            self.assertIsNotNone(token)
            self.assertTrue(pipe.consume_enable_admission(token, now=22.1,
                                                          current_stream=current, requested=False))
            self.assertFalse(pipe.consume_enable_admission(token, now=22.2,
                                                           current_stream=current, requested=False))
            for correction in [{"now": 24.1}, {"requested": True}, {"current_stream": None}]:
                pipe = SessionTransport(root, worker_pid=17)
                current = self.underlying_gate(pipe)
                values = {"now": 22.1, "current_stream": current, "requested": False} | correction
                self.assertFalse(pipe.consume_enable_admission(pipe.current_enable_admission(), **values))

    def _consecutive_off_receipts(self, nonce, kinds, count=7):
        for i in range(count):
            start = 16 + i * 1.75
            guest = GuestWitness(start - .05, "boot", "wine", 553850, 553850,
                                 33, 33, 100, 200, 123, 345, True, True)
            after = replace(guest, observed_at=start + 1.8)
            statuses = []
            for j in range(2):
                begin = start + j * .875
                end = begin + .875
                seq = 2 + 2 * i + j
                rows = [{"layer": 7, "frame": 100 * seq + f, "kind": kind, "time": begin + .4}
                        for f in range(1, 26) for kind in kinds]
                statuses.append({"schema": 1, "worker_pid": 17, "worker_nonce": nonce,
                    "vendor_dispatch_abi": 1, "vendor_dispatch_slots": 147,
                    "state": "disabled", "requested": False, "active": False,
                    "wmtr_session_receipts": {"scope": "unqualified_wmtr_receipts",
                      "sequence": seq, "loss": 0, "opened_at": begin, "closed_at": end,
                      "layers": [{"hwnd": 345, "layer": 7, "observed_at": end - .1,
                                  "visible": True, "foreground": True}],
                      "frames": rows}})
            yield i, guest, after, statuses

    def test_late_screen_receipt_restarts_off_continuity_at_next_clean_window(self):
        with TemporaryDirectory() as p:
            pipe = SessionTransport(Path(p).resolve(), worker_pid=17)
            nonce = "12345678-1234-1234-1234-123456789abc"
            for i, guest, after, statuses in self._consecutive_off_receipts(nonce, ("render", "real"), count=10):
                if i == 2:
                    batch = statuses[0]["wmtr_session_receipts"]
                    batch["frames"][1]["time"] = batch["opened_at"] - .01
                rates, approved = pipe.submit_owned_off_window(guest, after, off_held=True,
                    verified_worker_pid=17, statuses=statuses)
                if i == 2:
                    self.assertIsNone(rates["original_presented_fps"])
                if i == 3:
                    self.assertIsNotNone(rates["original_presented_fps"])
                self.assertEqual(approved, i == 9)

    def test_render_completion_without_screen_presentation_never_admits(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            nonce = "12345678-1234-1234-1234-123456789abc"
            # Even an exact foreground layer and >10 s of timely render
            # completions cannot substitute for its drawable presentations.
            for _, guest, after, statuses in self._consecutive_off_receipts(nonce, ("render",)):
                rates, approved = pipe.submit_owned_off_window(guest, after, off_held=True,
                    verified_worker_pid=17, statuses=statuses)
                self.assertIsNotNone(rates["original_render_fps"])
                self.assertIsNone(rates["original_presented_fps"])
                self.assertIsNone(rates["final_presented_fps"])
                self.assertFalse(approved)
                self.assertIsNone(pipe.current_enable_admission())
            self.assertFalse(pipe.publish_worker_claim(None, now=after.observed_at + .1,
                current_stream=pipe.stream_for_claim(), verified_worker_pid=17, status=statuses[-1]))
            self.assertFalse((root / "target.json").exists())

    def test_dev_attach_tag_required_across_batches_and_at_claim(self):
        from fxfg_guest_focus import FocusedGame
        from fxfg_wmtr_binding import (
            GuestBindingSample, GuestLayerEvent, GuestProcess, OwnedAttachmentJournal, WorkerIncarnation,
        )

        nonce = "12345678-1234-1234-1234-123456789abc"
        worker = WorkerIncarnation(17, nonce)
        process = GuestProcess("0a737198-0337-4a36-9a9a-5a1b692b16a7", 100, 200)
        focus = FocusedGame(process.boot, 33, process.pid, process.start)
        tag = "12" * 32
        for changed in ("none", "late", "old", "first_batch", "claim"):
            with self.subTest(changed=changed), TemporaryDirectory() as p:
                root = Path(p).resolve()
                pipe = SessionTransport(root, worker_pid=17)
                journal = OwnedAttachmentJournal(worker, process)
                self.assertTrue(journal.record(GuestLayerEvent(worker, process, 1, 72, tag, focus.xid)))
                for i, g0, g1, statuses in self._consecutive_off_receipts(nonce, ("render", "real")):
                    before = GuestBindingSample(focus, g0.observed_at, focus.xid, tag, 1)
                    after = replace(before, observed_at=g1.observed_at)
                    for status in statuses:
                        batch = status["wmtr_session_receipts"]
                        batch["dev_attach_tags_valid"] = True
                        batch["layers"][0]["dev_attach_tag"] = tag
                    if changed == "first_batch":
                        statuses[0]["wmtr_session_receipts"]["layers"][0]["dev_attach_tag"] = "34" * 32
                    if changed in ("late", "old"):
                        batch = statuses[0]["wmtr_session_receipts"]
                        batch["frames"][1]["time"] = batch["opened_at"] - (.02 if changed == "late" else .2)
                    rates, approved = pipe.submit_owned_off_window(before, after, off_held=True,
                        verified_worker_pid=17, statuses=statuses, dev_worker=worker, dev_journal=journal)
                    self.assertIsNone(rates["original_presented_fps"])
                    self.assertEqual(approved, i == 6 and changed not in ("first_batch", "old"))
                if changed == "claim":
                    statuses[-1]["wmtr_session_receipts"]["layers"][0]["dev_attach_tag"] = "34" * 32
                self.assertEqual(pipe.publish_worker_claim(pipe.current_enable_admission(),
                    now=after.observed_at + .1, current_stream=pipe.stream_for_claim(),
                    verified_worker_pid=17, status=statuses[-1]), changed in ("none", "late"))
                self.assertEqual((root / "target.json").exists(), changed in ("none", "late"))

    def test_only_consecutive_owned_native_batches_can_publish_worker_claim(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            pipe = SessionTransport(root, worker_pid=17)
            nonce = "12345678-1234-1234-1234-123456789abc"
            # The generic in-memory gate is not sufficient to write a worker claim.
            current = self.underlying_gate(pipe)
            self.assertFalse(pipe.publish_worker_claim(pipe.current_enable_admission(), now=22.1,
                current_stream=current, verified_worker_pid=17, status={}))
            self.assertFalse((root / "target.json").exists())

            pipe = SessionTransport(root, worker_pid=17)
            for i, guest, after, statuses in self._consecutive_off_receipts(nonce, ("render", "real")):
                _, approved = pipe.submit_owned_off_window(guest, after, off_held=True,
                    verified_worker_pid=17, statuses=statuses)
                self.assertEqual(approved, i == 6)
            token = pipe.current_enable_admission()
            self.assertTrue(pipe.publish_worker_claim(token, now=after.observed_at + .1,
                current_stream=pipe.stream_for_claim(), verified_worker_pid=17, status=statuses[-1]))
            claim = json.loads((root / "target.json").read_text())
            self.assertEqual(claim, dict(schema=1, worker_pid=17, worker_nonce=nonce, layer=7,
                                         receipt_sequence=15))
            self.assertEqual((root / "target.json").stat().st_mode & 0o777, 0o600)
            self.assertFalse(pipe.publish_worker_claim(token, now=after.observed_at + .1,
                current_stream=pipe.stream_for_claim(), verified_worker_pid=17, status=statuses[-1]))

    def test_uncertain_layer_rebinding_revokes_enable(self):
        with TemporaryDirectory() as p:
            pipe = SessionTransport(Path(p).resolve(), worker_pid=17)
            current = self.underlying_gate(pipe)
            token = pipe.current_enable_admission()
            self.assertIsNone(pipe.bind(None, None, []))
            self.assertFalse(pipe.consume_enable_admission(token, now=22.1,
                                                           current_stream=current, requested=False))

    def test_shutdown_or_pid_recycle_preserves_existing_file(self):
        with TemporaryDirectory() as p:
            root = Path(p).resolve()
            path = root / "last-game.json"
            path.write_text('old')
            for wrong in [GuestExit("boot", 100, 200, "shutdown", 12),
                          GuestExit("boot", 100, 201, "exit", 12),
                          GuestExit("boot", 100, 200, "exit", 11.25)]:
                transport = SessionTransport(root, worker_pid=17)
                transport.submit(*self.sample(transport))
                self.assertFalse(transport.exit(wrong))
                self.assertEqual(path.read_text(), 'old')
