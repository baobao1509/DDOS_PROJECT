"""Security fixtures. All files temporary, all firewall calls mocked here."""
import contextlib
import csv
import io
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'docker/detector'))
import live_controller as c
from csv_stream import CSVStream

FEATURES = [f'fixture_{i}' for i in range(65)]


def row():
    return dict(**{f: .05 for f in FEATURES}, **{'Flow ID': 'security-fixture', 'Timestamp':'fixture',
                'Src IP':'172.24.0.2', 'Dst Port':c.TARGET_PORT, 'Flow Duration':1})


class MalformedTests(unittest.TestCase):
    def test_missing_nan_inf_and_wrong_types_never_enforce(self):
        import pandas as pd
        for value in [None, float('nan'), float('inf'), '-inf', 'not-a-number']:
            frame = pd.DataFrame([row()])
            if value is None:
                frame = frame.drop(columns=[FEATURES[0]])
            else:
                frame[FEATURES[0]] = value
            with patch.object(c.subprocess, 'run') as nft, contextlib.redirect_stdout(io.StringIO()):
                if value is None:
                    with self.assertRaises(ValueError):
                        c.prepare_batch(frame, FEATURES, c.RecentSnapshots())
                else:
                    flows, x = c.prepare_batch(frame, FEATURES, c.RecentSnapshots())
                    self.assertTrue(flows.empty)
                    self.assertTrue(x.empty)
                nft.assert_not_called()

    def test_empty_and_half_written_files_wait_then_recover(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'sensor.csv'; path.touch()
            reader = CSVStream(path, skip_existing=False)
            self.assertEqual(reader.poll(), [])
            path.write_text('a,b\nvalue,')
            self.assertEqual(reader.poll(), [])
            with path.open('a') as handle: handle.write('2\n')
            self.assertEqual(reader.poll(), [{'a':'value','b':'2'}])


class OutOfLabTests(unittest.TestCase):
    def test_guard_rejects_before_any_nft_invocation(self):
        for address in ['8.8.8.8', '127.0.0.1', '::1', '172.24.0.2; nft flush ruleset']:
            with patch.object(c.subprocess, 'run') as nft:
                with self.assertRaises(ValueError): c.apply_source_rule(address, 'BLOCK')
                nft.assert_not_called()


class ProcessTests(unittest.TestCase):
    def start_fixture(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.csv = self.directory/'sensor.csv'
        self.calls = self.directory/'nft.jsonl'
        self.log = self.directory/'controller.log'
        output = self.log.open('w')
        self.addCleanup(output.close)
        self.process = subprocess.Popen([sys.executable, '-u', str(Path(__file__).with_name('controller_fixture.py')),
                                        '--csv', str(self.csv), '--calls', str(self.calls)],
                                       stdout=output, stderr=subprocess.STDOUT, cwd=ROOT)
        def stop():
            if self.process.poll() is None:
                self.process.terminate()
                try: self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill(); self.process.wait(timeout=5)
        self.addCleanup(stop)
        self.wait_for('READY:')

    def wait_for(self, text, timeout=8):
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            if text in self.log.read_text(): return
            if self.process.poll() is not None: break
            time.sleep(.05)
        self.fail(f'Missing {text}: {self.log.read_text()}')

    def test_sigterm_child_process_executes_cleanup(self):
        self.start_fixture()
        self.process.send_signal(signal.SIGTERM)
        self.assertEqual(self.process.wait(timeout=5), 0)
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()]
        self.assertEqual(calls[-1]['command'], ['nft','delete','table','inet',c.TABLE])
        self.assertIn('Firewall cleanup attempted', self.log.read_text())

    def test_missing_sensor_recovers_and_decides_after_creation(self):
        self.start_fixture()
        self.wait_for('READ/INFERENCE ERROR:')
        with self.csv.open('w', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(row()))
            writer.writeheader(); writer.writerow(row())
        self.wait_for('PASS')
        self.assertIsNone(self.process.poll())
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()]
        self.assertFalse(any(item['command'] == ['nft','-f','-'] for item in calls))


if __name__ == '__main__': unittest.main()
