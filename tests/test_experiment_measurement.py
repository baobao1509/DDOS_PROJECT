"""Unit tests use artificial clocks only; never experiment results."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("measurement", Path(__file__).resolve().parents[1] / "docker/detector/experiment_measurement.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.csv = self.directory / 'results.csv'
        self.marker = dict(experiment_id='unit_test', source_ip='172.24.0.2', target_ip='172.24.0.3',
                           target_port=9090, source_ports=[40000], t0_ns=1_000_000_000)
        (self.directory / 'active.json').write_text(json.dumps(self.marker))
        self.row = {'Src IP':'172.24.0.2', 'Dst IP':'172.24.0.3', 'Dst Port':9090, 'Src Port':40000, 'Protocol':6}
        self.measurement = m.ExperimentMeasurement(self.directory, self.csv)

    def test_durations_first_response_and_restart_dedup(self):
        event = self.measurement.begin(self.row, 'LIMIT', .01, 2_000_000_000)
        self.measurement.complete(event, 2_010_000_000)
        self.assertIsNone(self.measurement.begin(self.row, 'BLOCK', .9, 3_000_000_000))
        restarted = m.ExperimentMeasurement(self.directory, self.csv)
        self.assertIsNone(restarted.begin(self.row, 'LIMIT', .01, 4_000_000_000))
        with self.csv.open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 1)
        self.assertEqual(float(rows[0]['detection_delay_ms']), 1000)
        self.assertEqual(float(rows[0]['mitigation_ms']), 10)
        self.assertEqual(float(rows[0]['total_response_ms']), 1010)

    def test_wrong_flow_and_pass_are_not_detection(self):
        self.assertIsNone(self.measurement.begin({**self.row, 'Src Port':40001}, 'LIMIT', .1, 2_000_000_000))
        self.assertIsNone(self.measurement.begin(self.row, 'PASS', 0, 2_000_000_000))
        self.assertEqual(len(list(csv.DictReader(self.csv.read_text().splitlines()))), 0)

    def test_failure_does_not_move_t1_to_later_success(self):
        event = self.measurement.begin(self.row, 'BLOCK', .9, 2_000_000_000)
        self.measurement.fail(event, 'unit test failure')
        self.assertIsNone(self.measurement.begin(self.row, 'LIMIT', .1, 3_000_000_000))
        self.assertEqual(len(list(csv.DictReader(self.csv.read_text().splitlines()))), 0)

    def test_preexisting_guard_and_reversed_clock_not_measured(self):
        self.assertIsNone(self.measurement.begin(self.row, 'BLOCK', .9, 999))
        self.assertIsNone(self.measurement.begin(self.row, 'BLOCK', .9, 2_000_000_000, already_active=True))
        self.assertEqual(len(list(csv.DictReader(self.csv.read_text().splitlines()))), 0)


if __name__ == '__main__':
    unittest.main()
