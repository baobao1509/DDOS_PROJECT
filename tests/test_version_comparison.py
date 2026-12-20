"""Metric arithmetic/split fixtures, not fabricated evaluation results."""
import importlib.util
from pathlib import Path
import unittest
import tempfile
import json
import numpy as np
import pandas as pd

spec=importlib.util.spec_from_file_location('comparison',Path(__file__).resolve().parents[1]/'scripts/compare_versions.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class ComparisonTests(unittest.TestCase):
    def test_confusion_rates_and_score_auc(self):
        y=np.array([0,0,1,1]);score=np.array([.1,.4,.3,.9])
        a=m.actions(score,.2,.5)
        A=m.classification(y,score,a!='PASS');B=m.classification(y,score,a=='BLOCK')
        self.assertEqual((A['TP'],A['TN'],A['FP'],A['FN']),(2,1,1,0))
        self.assertEqual((B['TP'],B['TN'],B['FP'],B['FN']),(1,2,0,1))
        self.assertEqual(A['roc_auc'],B['roc_auc'])
        self.assertEqual(A['pr_auc'],B['pr_auc'])
        self.assertEqual(A['FPR'],.5);self.assertEqual(B['FNR'],.5)

    def test_partition_disjoint_and_strict_thresholds(self):
        frame=pd.DataFrame(dict(y=[0]*20+[1]*3,Timestamp=pd.date_range('2020-01-01',periods=23)))
        cal,ev=m.split_calibration(frame)
        self.assertEqual(cal.sum(),2);self.assertFalse((cal&ev).any())
        self.assertTrue((cal|ev).all());self.assertTrue((frame.loc[ev,'y']==1).sum()==3)
        self.assertEqual(m.actions(np.array([.1,.2,.21]),.1,.2).tolist(),['PASS','LIMIT','BLOCK'])
        self.assertIsNone(m.divide(0,0))

    def test_frozen_adaptive_rejects_unapproved_or_changed_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);(d/'versions').mkdir()
            policy=dict(version='adapt_123_abcdef12', accepted=True, bindings={'model':'hash'},
                        label_source='operator_controlled_lab_benign',validation_snapshots=100,
                        validation_flows=50,validation_false_block_rate=0,t_limit=.01,t_block=.03,
                        approved_ns=123,training_samples=100)
            def save():
                (d/'active.json').write_text(json.dumps(policy))
                (d/'versions'/f"{policy['version']}.json").write_text(json.dumps(policy))
            save()
            loaded=m.frozen_adaptive_policy(d,{'model':'hash'})
            self.assertEqual(loaded['t_block'],.03)
            self.assertEqual(loaded['status'],'evaluated')
            with self.assertRaises(ValueError):m.frozen_adaptive_policy(d,{'model':'changed'})
            policy['accepted']=False;save()
            with self.assertRaises(ValueError):m.frozen_adaptive_policy(d,{'model':'hash'})


if __name__=='__main__':unittest.main()
