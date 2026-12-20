"""File handoff regression checks, independent of TensorFlow/firewall."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('stream', Path(__file__).resolve().parents[1]/'docker/detector/csv_stream.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'flows.csv'
        self.path.write_text('a,b\nold,1\n')

    def append(self, text):
        with self.path.open('a') as stream:
            stream.write(text)

    def test_skip_history_and_no_repeated_reads(self):
        r = m.CSVStream(self.path)
        self.assertEqual(r.poll(), [])
        self.assertEqual(r.bytes_read, 0)
        self.append('new,2\n')
        self.assertEqual(r.poll(), [{'a':'new','b':'2'}])
        count = r.bytes_read
        for _ in range(10):
            self.assertEqual(r.poll(), [])
        self.assertEqual(r.bytes_read, count)

    def test_partial_row_waits_and_skips_existing_fragment(self):
        self.append('oldfrag,')
        r = m.CSVStream(self.path)
        self.append('1\nfresh,')
        self.assertEqual(r.poll(), [])
        self.append('3\n')
        self.assertEqual(r.poll(), [{'a':'fresh','b':'3'}])

    def test_rotation_and_truncation(self):
        r = m.CSVStream(self.path)
        self.path.write_text('a,b\nx,2\n')  # shorter than original
        self.assertEqual(r.poll(), [{'a':'x','b':'2'}])
        new = self.path.with_suffix('.new')
        new.write_text('a,b\ny,3\n'); new.replace(self.path)
        self.assertEqual(r.poll(), [{'a':'y','b':'3'}])
        self.assertEqual(r.resets, 2)

    def test_missing_file_created_later_is_not_history(self):
        self.path.unlink()
        r = m.CSVStream(self.path)
        self.assertFalse(r.has_backlog)
        self.path.write_text('a,b\nfirst,1\n')
        self.assertEqual(r.poll(), [{'a':'first','b':'1'}])

    def test_bounded_batches_preserve_order_and_reject_bad_columns(self):
        r = m.CSVStream(self.path, skip_existing=False, max_rows=2)
        self.append('a,b\nbad,row,extra\nsecond,2\nthird,3\n')
        records = []
        while True:
            records.extend(r.poll())
            if not r.has_backlog:
                break
        self.assertEqual([row['a'] for row in records], ['old','second','third'])
        self.assertEqual(r.invalid_rows, 1)


if __name__ == '__main__':
    unittest.main()
