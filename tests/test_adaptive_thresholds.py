"""Unit fixtures only; temporary files, no live calibration claims."""
import contextlib
import importlib.util
import io
import json
from unittest.mock import patch
from pathlib import Path
import tempfile
import time
import unittest

spec = importlib.util.spec_from_file_location('adaptive', Path(__file__).resolve().parents[1]/'docker/detector/adaptive_thresholds.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.output = contextlib.redirect_stdout(io.StringIO()); self.output.__enter__()
        self.addCleanup(lambda: self.output.__exit__(None, None, None))
        self.directory = Path(self.tmp.name)
        self.a = m.AdaptiveThresholds(self.directory, (.002, .021), {'model':'test'}, mode='apply')
        self.addCleanup(self.a.close)
        self.marker = dict(label_source='operator_controlled_lab_benign', source_ip='172.24.0.4',
                           target_ip='172.24.0.3', target_port=9090, source_ports=list(range(40000,40500)),
                           t0_ns=time.time_ns(), expires_ns=time.time_ns()+1_000_000_000_000)
        m.atomic_json(self.directory/'labels'/'benign_active.json', self.marker)

    def row(self, i):
        return {'Flow ID':f'flow-{i}', 'Timestamp':'unit-fixture', 'Src IP':'172.24.0.4',
                'Dst IP':'172.24.0.3', 'Src Port':40000+i,'Dst Port':9090,'Protocol':6}

    def train(self, high=False):
        for i in range(100):
            self.a.observe(self.row(i//2), .9 if high else .01+i*.0009)

    def validate(self, score=.05):
        for i in range(100):
            self.a.observe(self.row(100+i//2), score)

    def test_promotes_only_after_new_flow_shadow_validation_and_versions(self):
        self.train()
        self.assertIsNotNone(self.a.candidate)
        self.assertFalse(self.a.can_enforce)
        for _ in range(100):
            self.a.observe(self.row(0), .05)
        self.assertEqual(len(self.a.validation),0)
        self.validate()
        self.assertTrue(self.a.can_enforce)
        self.assertGreater(self.a.thresholds[1], .021)
        versions=list((self.directory/'versions').glob('*.json'))
        self.assertEqual(len(versions),1)
        saved=json.loads(versions[0].read_text())
        self.assertTrue(saved['accepted'])
        self.assertEqual(saved['validation_false_block_rate'],0)
        self.assertEqual(saved['bindings'],{'model':'test'})

    def test_unknown_source_or_unreserved_port_never_learns(self):
        self.a.observe({**self.row(1),'Src IP':'172.24.0.2'},1)
        self.a.observe({**self.row(1),'Src Port':1234},0)
        self.assertEqual(len(self.a.training),0)

    def test_many_updates_of_one_flow_do_not_satisfy_minimum(self):
        for _ in range(150): self.a.observe(self.row(1), .01)
        self.assertIsNone(self.a.candidate)
        self.assertFalse(self.a.can_enforce)

    def test_safety_cap_rejects(self):
        self.train(high=True)
        self.assertIsNone(self.a.candidate)
        self.assertIsNone(self.a.active)

    def test_bad_validation_rejects_without_changing_policy(self):
        self.train(); self.validate(.8)
        self.assertIsNone(self.a.active)
        self.assertEqual(self.a.thresholds,(.002,.021))
        self.assertFalse(self.a.can_enforce)

    def test_shadow_approval_never_enforces_and_rollback_pauses(self):
        self.a.mode='shadow'
        self.train(); self.validate()
        self.assertIsNotNone(self.a.active)
        self.assertFalse(self.a.can_enforce)
        self.a.mode='apply'
        m.atomic_json(self.directory/'control.json',dict(request_id='unit-test',command='rollback-offline'))
        self.a.tick()
        self.assertTrue(self.a.paused)
        self.assertTrue(self.a.can_enforce)
        self.assertEqual(self.a.thresholds,(.002,.021))
        self.assertEqual(len(list((self.directory/'versions').glob('*.json'))),1)

    def test_explicit_resume_checks_version_and_model_binding(self):
        self.train(); self.validate()
        version = self.a.active['version']
        self.a.close()
        resumed = m.AdaptiveThresholds(self.directory, (.002,.021), {'model':'test'}, mode='apply', resume_approved=True)
        self.addCleanup(resumed.close)
        self.assertTrue(resumed.can_enforce)
        self.assertEqual(resumed.active['version'], version)
        resumed.close()
        with self.assertRaisesRegex(ValueError, 'artifacts'):
            m.AdaptiveThresholds(self.directory, (.002,.021), {'model':'changed'}, resume_approved=True)

    def test_learned_policy_never_expires_and_auto_loads_after_restart(self):
        self.train(); self.validate()
        version = self.a.active['version']
        thresholds = self.a.thresholds
        self.assertNotIn('expires_ns', self.a.active)
        with patch.object(m.time, 'time_ns', return_value=time.time_ns()+100*3600*1_000_000_000):
            self.a.tick()
        self.assertEqual(self.a.thresholds, thresholds)
        self.assertTrue(self.a.can_enforce)
        # Older saved versions may contain the old expiry field: ignore it too.
        legacy = dict(self.a.active, expires_ns=1)
        m.atomic_json(self.directory/'active.json', legacy)
        m.atomic_json(self.directory/'versions'/(version+'.json'), legacy)
        self.a.close()
        restarted = m.AdaptiveThresholds(self.directory, (.002,.021), {'model':'test'}, mode='apply')
        self.addCleanup(restarted.close)
        self.assertEqual(restarted.active['version'],version)
        self.assertEqual(restarted.thresholds, thresholds)
        self.assertTrue(restarted.can_enforce)

    def test_rejected_candidate_retains_previous_approved_policy(self):
        self.train(); self.validate()
        version = self.a.active['version']
        thresholds = self.a.thresholds
        self.train(high=True)
        self.assertEqual(self.a.active['version'], version)
        self.assertEqual(self.a.thresholds, thresholds)

    def test_does_not_learn_firewall_feedback_from_same_label_run(self):
        self.a.observe(self.row(1), .01, intervened=True)
        self.a.observe(self.row(2), .02)
        self.assertEqual(len(self.a.training),0)

    def test_expired_or_old_manifest_rejected(self):
        self.marker['t0_ns']=self.a.started_ns-1
        m.atomic_json(self.directory/'labels'/'benign_active.json',self.marker)
        self.a.observe(self.row(1),.01)
        self.assertEqual(len(self.a.training),0)


if __name__ == '__main__':
    unittest.main()
