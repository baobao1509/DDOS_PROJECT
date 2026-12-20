"""Summary arithmetic only; fixture times never become benchmark observations."""
import importlib.util
from pathlib import Path
import unittest
import ast
import json
import tempfile

spec=importlib.util.spec_from_file_location('timing',Path(__file__).resolve().parents[1]/'scripts/measure_response_times.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class TimingTests(unittest.TestCase):
    def test_empty_is_not_zero_and_percentiles_linear(self):
        self.assertIsNone(m.stats([])['mean_ms'])
        self.assertEqual(m.stats([1,3])['median_ms'],2)
        self.assertAlmostEqual(m.stats([1,3])['p95_ms'],2.9)
        self.assertAlmostEqual(m.stats([1,3])['p99_ms'],2.98)

    def test_failures_retained_and_actions_separate(self):
        rows=[dict(version='V1',status='SUCCESS',first_action='BLOCK',detection_delay_ms=10,
                   mitigation_ms=2,end_to_end_response_ms=12),dict(version='V1',status='FAILED',first_action='')]
        summary=m.summaries(rows,30)
        allrow=summary[0];limitrow=summary[3];blockrow=summary[6]
        self.assertEqual((allrow['attempted'],allrow['successful'],allrow['failed'],allrow['not_attempted']),(2,1,1,28))
        self.assertEqual(allrow['mean_ms'],10)
        self.assertIsNone(limitrow['mean_ms'])
        self.assertEqual(blockrow['mean_ms'],10)
        self.assertEqual(summary[9]['attempted'],0)

    def test_trial_filter_rejects_other_connections(self):
        marker=dict(source_ip='172.24.0.2',target_ip='172.24.0.3',target_port=9090,source_ports=[40001])
        row={'Src IP':'172.24.0.2','Dst IP':'172.24.0.3','Dst Port':'9090','Protocol':'6','Src Port':'40001'}
        self.assertTrue(m.matches_experiment(row,marker))
        for key,value in [('Src IP','172.24.0.4'),('Dst IP','172.24.0.9'),('Dst Port',8080),('Protocol',17),('Src Port',40002)]:
            self.assertFalse(m.matches_experiment({**row,key:value},marker))
        self.assertFalse(m.matches_experiment({'Src Port':'bad'},marker))

    def test_wrapper_filters_before_seen_and_preprocessing(self):
        import pandas as pd
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def prepare(frame,*args):
                calls.append(frame.copy())
                return frame,frame[['feature']]
            nodes=ast.parse(m.CONTROLLER)
            function=next(n for n in nodes.body if isinstance(n,ast.FunctionDef) and n.name=='prepare_current_experiment')
            namespace=dict(prepare=prepare,cfg={'directory':tmp},Path=Path,json=json,
                           isolation=dict(received=0,matched=0,excluded=0),matches_experiment=m.matches_experiment)
            exec(compile(ast.Module(body=[function],type_ignores=[]),'<fixture>','exec'),namespace)
            run=namespace['prepare_current_experiment']
            row={'Src IP':'172.24.0.2','Dst IP':'172.24.0.3','Dst Port':9090,'Protocol':6,'Src Port':40001,'feature':.9}
            frame=pd.DataFrame([row,{**row,'Src Port':39999}])
            flows,_=run(frame,['feature'],object())
            self.assertTrue(flows.empty);self.assertEqual(calls,[])
            marker=dict(source_ip=row['Src IP'],target_ip=row['Dst IP'],target_port=9090,source_ports=[40001])
            (Path(tmp)/'active.json').write_text(json.dumps(marker))
            flows,x=run(frame,['feature'],object())
            self.assertEqual(len(calls),1)
            self.assertEqual(flows['Src Port'].tolist(),[40001])
            self.assertEqual(x['feature'].tolist(),[.9])
            self.assertEqual(frame['Src Port'].tolist(),[40001,39999])
            self.assertEqual(namespace['isolation']['excluded'],3)


if __name__=='__main__':unittest.main()
