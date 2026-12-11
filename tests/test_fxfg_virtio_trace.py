import unittest

from scripts.fxfg_virtio_trace import summarize


def event(side, timestamp, tid, seq, *, device=0, queue=0, ctx=7, typ=None):
    typ = typ or ("0x207" if side == "queue" else "0x1100")
    return (f"  worker-{tid} [001] ...1 {timestamp}: virtio_gpu_cmd_{side}: "
            f"vdev={device} vq={queue} name=control type={typ} flags=0x1 "
            f"fence_id=0 ctx_id={ctx} num_free=10 seqno={seq}\n")


class Trace(unittest.TestCase):
    def test_joins_worker_response_to_owned_submit_by_device_queue_seq(self):
        raw = [event("queue", "1.0", 123, 9), event("response", "1.1", 1, 9, device=2),
               event("response", "1.2", 1, 9), event("queue", "1.3", 124, 10)]
        obs = summarize(raw, {123})
        self.assertEqual(obs["matched_responses"], 1)
        self.assertEqual(obs["last_owned_submit_ns"], 1000000000)
        self.assertEqual(obs["last_matched_response_ns"], 1200000000)

    def test_response_error_is_not_success(self):
        obs = summarize([event("queue", "1.0", 123, 9),
                         event("response", "1.1", 1, 9, typ="0x1200")], {123})
        self.assertEqual(obs["matched_responses"], 1)
        self.assertEqual(obs["ok_nodata_responses"], 0)

    def test_duplicates_lost_incomplete_and_unknown_are_not_no_submits(self):
        duplicate = [event("queue", "1.0", 123, 9),
                     event("queue", "1.1", 124, 9), event("response", "1.2", 1, 9)]
        obs = summarize(duplicate, {123})
        self.assertEqual(obs["matched_responses"], 0)
        self.assertEqual(obs["ambiguous_owned_keys"], 1)
        self.assertEqual(summarize(["CPU:1 [LOST 17 EVENTS]\n"], {123})["warnings"],
                         ["lost_records"])
        self.assertIn("unsupported_event", summarize(["virtio_gpu_cmd_queue: wrong\n"], {123})["warnings"])
        self.assertIsNone(summarize([], {123})["last_owned_submit_ns"])

    def test_instantaneous_or_late_response_is_not_assumed(self):
        obs = summarize([event("response", "0.9", 1, 9), event("queue", "1.0", 123, 9)], {123})
        self.assertEqual(obs["matched_responses"], 0)
        self.assertEqual(obs["without_observed_response"], 1)
