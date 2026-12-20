"""Figure data arithmetic tests; fixtures never become experimental plots."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np
import pandas as pd

spec=importlib.util.spec_from_file_location('figures',Path(__file__).resolve().parents[1]/'scripts/scientific_figures.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class FigureTests(unittest.TestCase):
    def test_class_normalization_and_zoom_denominator(self):
        records=pd.DataFrame(dict(y=[0,0,1,1,1,1],score=[.1,.8,.1,.2,.8,.9]))
        full=m.histogram(records,np.array([0,.5,1]))
        for label in ['BENIGN','ATTACK']:
            part=full[full.label==label]
            self.assertAlmostEqual(float((part.density*(part.bin_right-part.bin_left)).sum()),1)
        zoom=m.histogram(records,np.array([0,.25,.5]))
        self.assertAlmostEqual(float(zoom[zoom.label=='BENIGN'].probability.sum()),.5)
        self.assertAlmostEqual(float(zoom[zoom.label=='ATTACK'].probability.sum()),.5)

    def test_auc_uses_ranking_scores(self):
        records=pd.DataFrame(dict(y=[0,0,1,1],score=[.1,.4,.3,.9]))
        roc,pr,metrics=m.curves(records)
        self.assertAlmostEqual(metrics['roc_auc'],.75)
        self.assertAlmostEqual(metrics['pr_auc_average_precision'],5/6)
        self.assertEqual(len(roc),5)
        self.assertTrue(pd.isna(pr.threshold.iloc[-1]))

    def test_reject_invalid_or_overlapping_source_records(self):
        records=pd.DataFrame(dict(record_position=[0,1,2],partition=['calibration','evaluation','evaluation'],y=[0,0,1],family=['BENIGN','BENIGN','Syn'],score=[.1,.2,.9]))
        thresholds=dict(calibration=dict(records=1,BENIGN=1,ATTACK=0),evaluation=dict(records=2,BENIGN=1,ATTACK=1),V2=dict(t_limit=.1,t_block=.2))
        m.validate(records,thresholds)
        for bad in [records.assign(score=[.1,np.inf,.9]), records.assign(record_position=[0,0,2]),records.assign(y=[1,0,1])]:
            with self.assertRaises(ValueError):m.validate(bad,thresholds)


if __name__=='__main__':unittest.main()
