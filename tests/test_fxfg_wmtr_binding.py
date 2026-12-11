from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fxfg_guest_focus import FocusedGame
from fxfg_wmtr_binding import (
    GuestBindingSample, GuestLayerEvent, GuestProcess, NativeLayer, NativeSnapshot,
    OwnedAttachmentJournal, PrivateGuestWire, WorkerIncarnation, native_dev_snapshot, private_wire_tag,
)


WORKER = WorkerIncarnation(423, "a7310880-be4e-4f7e-97b4-a67849d16bc2")
PROCESS = GuestProcess("0a737198-0337-4a36-9a9a-5a1b692b16a7", 4336, 7449)
TOKEN = "12" * 32
NEXT = "34" * 32
CREATE = GuestLayerEvent(WORKER, PROCESS, 1, 72, TOKEN, 0x100003)
RELEASE = replace(CREATE, sequence=2, call=73)
FOCUS = FocusedGame(PROCESS.boot, 0x100003, PROCESS.pid, PROCESS.start)
BEFORE = GuestBindingSample(FOCUS, 10, FOCUS.xid, TOKEN, 1)
AFTER = replace(BEFORE, observed_at=11)
LAYER = NativeLayer(7, TOKEN, True, True, 10.5)
STATUS = NativeSnapshot(WORKER, 4, 0, 10.6, (LAYER,))


class WMTRBindingTests(unittest.TestCase):
    def new(self, *, create=True):
        j = OwnedAttachmentJournal(WORKER, PROCESS)
        if create:
            self.assertTrue(j.record(CREATE))
        return j

    def test_exact_call72_and_exact_xid_with_no_wine_pid(self):
        stream = self.new().qualify(BEFORE, AFTER, STATUS)
        self.assertEqual((stream.app_id, stream.guest_pid, stream.focused_xid,
                          stream.layer_generation), (553850, 4336, FOCUS.xid, 7))

    def test_no_continuity_on_wrong_worker_pid_start_or_boot(self):
        for event in (
            replace(CREATE, worker=replace(WORKER, pid=400)),
            replace(CREATE, worker=replace(WORKER, nonce=PROCESS.boot)),
            replace(CREATE, process=replace(PROCESS, start=1)),
            replace(CREATE, process=replace(PROCESS, boot=WORKER.nonce)),
            replace(CREATE, process=replace(PROCESS, pid=1234)),
        ):
            with self.subTest(event=event):
                j = self.new(create=False)
                self.assertFalse(j.record(event))
                self.assertFalse(j.record(CREATE))
                self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))

    def test_focus_pid_recycle_or_same_process_wrong_xid_rejected(self):
        for end in (
            replace(AFTER, focus=replace(FOCUS, linux_start=1)),
            replace(AFTER, producer_xid=0),
            replace(AFTER, producer_xid=FOCUS.xid + 1),
            replace(AFTER, focus=replace(FOCUS, xid=FOCUS.xid + 1)),
            replace(AFTER, token=NEXT),
            replace(AFTER, lifecycle_sequence=2),
            replace(AFTER, observed_at=13),
        ):
            self.assertIsNone(self.new().qualify(BEFORE, end, STATUS))

    def test_target_must_be_unique_native_and_guest(self):
        for status in (
            replace(STATUS, layers=(LAYER, replace(LAYER, visible=False, token=NEXT))),
            replace(STATUS, layers=(replace(LAYER, token=NEXT),)),
            replace(STATUS, layers=(replace(LAYER, foreground=False),)),
            replace(STATUS, layers=(replace(LAYER, observed_at=9.9),)),
            replace(STATUS, closed_at=11.1),
            replace(STATUS, worker=replace(WORKER, nonce=PROCESS.boot)),
            replace(STATUS, loss=1),
            replace(STATUS, loss=False),
        ):
            self.assertIsNone(self.new().qualify(BEFORE, AFTER, status))
        j = self.new()
        self.assertTrue(j.record(replace(CREATE, sequence=2, token=NEXT)))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))

    def test_replay_duplicate_drop_or_truncation_invalidates(self):
        for event in (CREATE, replace(CREATE, sequence=2), replace(RELEASE, sequence=3),
                      replace(RELEASE, call=99), replace(RELEASE, token=NEXT)):
            j = self.new()
            self.assertFalse(j.record(event))
            self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))
        j = self.new()
        j.invalidate()
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))

    def test_release_requires_new_tag_and_host_generation(self):
        j = self.new()
        self.assertIsNotNone(j.qualify(BEFORE, AFTER, STATUS))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))
        self.assertTrue(j.record(RELEASE))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))
        self.assertTrue(j.record(replace(CREATE, sequence=3, token=NEXT)))
        before = replace(BEFORE, token=NEXT, observed_at=12, lifecycle_sequence=3)
        after = replace(AFTER, token=NEXT, observed_at=13, lifecycle_sequence=3)
        layer = replace(LAYER, token=NEXT, observed_at=12.5)
        status = replace(STATUS, sequence=5, closed_at=12.6, layers=(layer,))
        self.assertIsNone(j.qualify(before, after, status))
        accepted = j.qualify(before, after, replace(status, sequence=6, closed_at=12.7,
                                                     layers=(replace(layer, generation=8),)))
        self.assertEqual(accepted.layer_generation, 8)
        self.assertFalse(j.record(replace(CREATE, sequence=4)))

    def test_host_loss_and_out_of_order_status_cannot_be_smoothed_over(self):
        j = self.new()
        self.assertIsNone(j.qualify(BEFORE, AFTER, replace(STATUS, loss=1)))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))
        j = self.new()
        self.assertIsNone(j.qualify(BEFORE, AFTER, replace(STATUS, sequence=5, layers=())))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))
        self.assertIsNotNone(j.qualify(BEFORE, AFTER, replace(STATUS, sequence=6, closed_at=10.7)))

    def test_lifecycle_churn_inside_focus_bracket_refuses_even_when_target_same(self):
        j = self.new()
        self.assertTrue(j.record(replace(CREATE, sequence=2, token=NEXT)))
        self.assertTrue(j.record(replace(RELEASE, sequence=3, token=NEXT)))
        self.assertIsNone(j.qualify(BEFORE, replace(AFTER, lifecycle_sequence=3), STATUS))

    def test_wire_vector_and_real_status_entry_shape(self):
        key = bytes(range(32))
        token = private_wire_tag(key, 7, 89, 101)
        self.assertEqual(token, "6f98d4e9192a8595a95c439bfb1bc264f1100a7fd6aa64bdc7668a38217d214f")
        self.assertNotEqual(token, private_wire_tag(key, 7, 89, 102))
        self.assertNotEqual(token, private_wire_tag(key, 7, 90, 101))
        self.assertNotEqual(token, private_wire_tag(key, 8, 89, 101))
        self.assertNotEqual(token, private_wire_tag(bytes(range(1, 33)), 7, 89, 101))
        for args in ((bytes(32), 7, 89, 101), (key, True, 89, 101),
                     (key, 7, 0, 101), (key, 7, 89, 2**64)):
            self.assertIsNone(private_wire_tag(*args))

        row = dict(layer=7, observed_at=10.5, visible=True, foreground=True, dev_attach_tag=token)
        receipts = dict(scope="unqualified_wmtr_receipts", sequence=4, closed_at=10.6,
                        layers=[row], dev_attach_tags_valid=True, loss=0, frames=[])
        worker_status = dict(schema=1, worker_pid=WORKER.pid, worker_nonce=WORKER.nonce,
                             vendor_dispatch_abi=1, vendor_dispatch_slots=147,
                             wmtr_session_receipts=receipts)
        status = native_dev_snapshot(WORKER, worker_status)
        self.assertEqual(status.layers[0].token, token)
        j = self.new(create=False)
        event = PrivateGuestWire(WORKER, PROCESS, 1, 72, FOCUS.xid, 7, 89, 101)
        self.assertTrue(j.record_private_wire(event, key))
        self.assertIsNotNone(j.qualify(replace(BEFORE, token=token),
                                      replace(AFTER, token=token), status))
        self.assertIsNone(native_dev_snapshot(WORKER, {**worker_status, "worker_nonce": PROCESS.boot}))
        malformed = {**receipts, "dev_attach_tags_valid": 1}
        self.assertIsNone(native_dev_snapshot(WORKER, {**worker_status, "wmtr_session_receipts": malformed}))
        malformed = {**receipts, "layers": [{**row, "dev_attach_tag": 101}]}
        self.assertIsNone(native_dev_snapshot(WORKER, {**worker_status, "wmtr_session_receipts": malformed}))
        j2 = self.new(create=False)
        self.assertTrue(j2.record_private_wire(replace(event, xid=FOCUS.xid + 1), key))
        self.assertIsNone(j2.qualify(replace(BEFORE, token=token), replace(AFTER, token=token), status))
        aborted = {**receipts, "sequence": 5, "dev_attach_tags_valid": False}
        aborted = native_dev_snapshot(WORKER, {**worker_status, "wmtr_session_receipts": aborted})
        self.assertGreater(aborted.loss, 0)
        self.assertIsNone(j.qualify(replace(BEFORE, token=token), replace(AFTER, token=token), aborted))

    def test_epoch_capacity_fails_closed(self):
        j = self.new(create=False)
        for sequence in range(1, 65):
            token = f"{(sequence + 1) // 2:064x}"
            call = 72 if sequence % 2 else 73
            self.assertTrue(j.record(GuestLayerEvent(WORKER, PROCESS, sequence, call, token, FOCUS.xid)))
        self.assertFalse(j.record(replace(CREATE, sequence=65)))
        self.assertIsNone(j.qualify(BEFORE, AFTER, STATUS))


if __name__ == "__main__":
    unittest.main()
