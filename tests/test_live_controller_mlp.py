"""Controller regression tests; nftables and model are mocked (no real rules)."""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docker/detector"))
spec = importlib.util.spec_from_file_location("controller", ROOT / "docker/detector/live_controller.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
FEATURES = json.loads((ROOT / "results/mlp_features.json").read_text())


def snapshot(duration=1):
    # Synthetic values test control flow only; no model quality evaluation.
    row = {c.COLUMN_MAP.get(f, f): 1.0 for f in FEATURES}
    row.update({"Flow ID": "test-flow", "Flow Duration": duration,
                "Src IP": "172.24.0.2", "Dst Port": 9090})
    return pd.DataFrame([row])


@contextlib.contextmanager
def stream_frames(frames):
    class Reader:
        bytes_read = invalid_rows = resets = 0
        has_backlog = False
        def poll(self):
            return frames.pop(0).to_dict("records")
    with patch("csv_stream.CSVStream", return_value=Reader()):
        yield


class ControllerTests(unittest.TestCase):
    def test_strict_boundaries_and_source_validation(self):
        self.assertEqual(c.decide_action(.1, .1, .2), "PASS")
        self.assertEqual(c.decide_action(.2, .1, .2), "LIMIT")
        self.assertEqual(c.decide_action(.21, .1, .2), "BLOCK")
        self.assertTrue(c.safe_source_ip("172.24.0.2"))
        for ip in ("8.8.8.8", "172.24.0.2; echo bad", "::1"):
            self.assertFalse(c.safe_source_ip(ip))

    def test_completed_vector_same_duration_is_not_dropped(self):
        partial = snapshot().iloc[0]
        completed = partial.copy()
        completed["RST Flag Count"] = 1
        self.assertEqual(c.snapshot_key(partial, FEATURES), c.snapshot_key(partial.copy(), FEATURES))
        self.assertNotEqual(c.snapshot_key(partial, FEATURES), c.snapshot_key(completed, FEATURES))

    def test_dry_run_no_firewall(self):
        output = io.StringIO()
        with patch("sys.argv", ["controller", "--dry-run", "--once"]), \
             patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .1, .2)), \
             stream_frames([snapshot()]), \
             patch.object(c, "predict_scores", return_value=np.array([.21])) as predict, \
             patch.object(c.subprocess, "run") as nft, \
             contextlib.redirect_stdout(output):
            c.main()
        predict.assert_called_once()
        nft.assert_not_called()
        self.assertIn("action=BLOCK", output.getvalue())

    def test_invalid_or_missing_feature_no_inference(self):
        for frame in (snapshot().drop(columns=[FEATURES[0]]),
                      snapshot().assign(**{FEATURES[0]: np.inf})):
            with patch("sys.argv", ["controller", "--dry-run", "--once"]), \
                 patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .1, .2)), \
                 stream_frames([frame]), \
                 patch.object(c, "predict_scores") as predict, \
                 patch.object(c.subprocess, "run") as nft, \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises((ValueError, RuntimeError)):
                    c.main()
            predict.assert_not_called()
            nft.assert_not_called()

    def test_exception_after_enforcement_still_cleans(self):
        with patch("sys.argv", ["controller"]), \
             patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .1, .2)), \
             stream_frames([snapshot()]), \
             patch.object(c, "predict_scores", return_value=np.array([.3])), \
             patch.object(c.time, "sleep", side_effect=RuntimeError("poll failure")), \
             patch.object(c.subprocess, "run") as nft, \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "poll failure"):
                c.main()
        self.assertEqual(nft.call_args.args[0], ["nft", "delete", "table", "inet", "ddos_guard"])

    def test_adaptive_warmup_shadow_and_approved_policy_gate_firewall(self):
        for mode, ready, score, expected_batch in (("apply", False, .9, False),
                                                    ("shadow", False, .9, False),
                                                    ("apply", True, .05, False),
                                                    ("apply", True, .9, True)):
            adaptive = Mock()
            adaptive.active = {"version": "unit-test"} if ready else None
            adaptive.thresholds = (.1, .2)
            adaptive.can_enforce = ready
            adaptive.bootstrapped = ready
            with patch("sys.argv", ["controller", "--adapt", mode]), \
                 patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .002, .021)), \
                 patch("adaptive_thresholds.AdaptiveThresholds", return_value=adaptive), \
                 patch("adaptive_thresholds.artifact_bindings", return_value={"unit":"test"}), \
                 stream_frames([snapshot()]), \
                 patch.object(c, "predict_scores", return_value=np.array([score])), \
                 patch.object(c.time, "sleep", side_effect=KeyboardInterrupt), \
                 patch.object(c.subprocess, "run") as nft, contextlib.redirect_stdout(io.StringIO()):
                c.main()
            batches = [call for call in nft.call_args_list if call.args[0] == ["nft", "-f", "-"]]
            self.assertEqual(bool(batches), expected_batch, (mode, ready, score))
            if mode == "shadow":
                nft.assert_not_called()
            adaptive.close.assert_called_once()

    def test_expiry_of_one_source_does_not_remove_other_source(self):
        clock = [0.0]
        steps = iter([2.0, 11.0, 13.0])
        batches = []
        def sleep(_):
            try:
                clock[0] = next(steps)
            except StopIteration:
                raise KeyboardInterrupt
        first = snapshot(1)
        second = snapshot(2).assign(**{"Src IP": "172.24.0.4", "Flow ID": "second-flow"})
        empty = pd.DataFrame(columns=["Dst Port"])
        with patch("sys.argv", ["controller"]), \
             patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .1, .2)), \
             stream_frames([first, second, empty, empty]), \
             patch.object(c, "predict_scores", side_effect=[np.array([.15]), np.array([.3])]), \
             patch.object(c.time, "monotonic", side_effect=lambda: clock[0]), \
             patch.object(c.time, "sleep", side_effect=sleep), \
             patch.object(c, "run_nft_batch", side_effect=lambda cmds: batches.append((clock[0], cmds))), \
             patch.object(c.subprocess, "run"), contextlib.redirect_stdout(io.StringIO()):
            c.main()
        deletes = [(at, cmds[-1]) for at, cmds in batches if cmds[-1].startswith("delete chain")]
        self.assertEqual(deletes, [(11.0, "delete chain inet ddos_guard src_172_24_0_2"),
                                    (13.0, "delete chain inet ddos_guard src_172_24_0_4")])

    def test_enforcement_escalation_keep_ttl_cleanup(self):
        output = io.StringIO()
        clock = [0.0]
        sleeps = [0]

        def sleep(_):
            sleeps[0] += 1
            if sleeps[0] == 4:
                clock[0] = 20.0  # original TTL is 10 seconds
            elif sleeps[0] == 5:
                raise KeyboardInterrupt
            else:
                clock[0] += 1

        frames = [pd.DataFrame(columns=["Dst Port"])] + [snapshot(i) for i in range(1, 6)]
        with patch("sys.argv", ["controller"]), \
             patch.object(c, "load_mlp", return_value=(None, None, FEATURES, .1, .2)), \
             stream_frames(frames[1:]), \
             patch.object(c, "predict_scores", side_effect=[np.array([s]) for s in [.15, .3, .15, .05, .05]]), \
             patch.object(c.time, "monotonic", side_effect=lambda: clock[0]), \
             patch.object(c.time, "sleep", side_effect=sleep), \
             patch.object(c.subprocess, "run") as nft, \
             contextlib.redirect_stdout(output):
            c.main()
        log = output.getvalue()
        for text in ("ENFORCED src=172.24.0.2 action=LIMIT", "LIMIT->BLOCK",
                     "ENFORCED src=172.24.0.2 action=BLOCK", "active=BLOCK new=LIMIT",
                     "ROLLBACK src=172.24.0.2 previous_action=BLOCK", "cleanup attempted"):
            self.assertIn(text, log)
        calls = [call.args[0] for call in nft.call_args_list]
        self.assertEqual(sum(args[:3] == ["nft", "delete", "table"] for args in calls), 2)
        self.assertTrue(all("nat" not in args for args in calls))
        self.assertTrue(all(args[0] == "nft" for args in calls))


if __name__ == "__main__":
    unittest.main()
