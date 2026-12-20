#!/usr/bin/env python3
"""Six focused unit test cases. Legacy regression suite is kept separately."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests/security'), str(ROOT/'tests'), str(ROOT/'docker/detector')]
from suite_support import run_suite, one_test
import live_controller as c
from test_safety import MalformedTests
from test_csv_stream import StreamTests


def decision(score, expected):
    actual = c.decide_action(score, .1, .2)
    assert actual == expected, f'{score}: expected {expected}, got {actual}'
    return dict(actual=f'score={score} → {actual}', score=score, action=actual)


def strict_boundaries():
    low, high = c.decide_action(.1, .1, .2), c.decide_action(.2, .1, .2)
    assert (low, high) == ('PASS', 'LIMIT'), (low, high)
    return dict(actual='score=t_limit → PASS; score=t_block → LIMIT')


CASES = [
    ('UNIT-01', 'Score thấp được PASS', '0.05 → PASS', lambda: decision(.05, 'PASS')),
    ('UNIT-02', 'Score giữa hai ngưỡng được LIMIT', '0.15 → LIMIT', lambda: decision(.15, 'LIMIT')),
    ('UNIT-03', 'Score cao được BLOCK', '0.3 → BLOCK', lambda: decision(.3, 'BLOCK')),
    ('UNIT-04', 'Score bằng ngưỡng không vượt mức', '=t_limit: PASS; =t_block: LIMIT', strict_boundaries),
    ('UNIT-05', 'CSV rỗng/ghi dở chờ đủ dòng mới đọc', 'Chỉ trả record sau newline',
     lambda: one_test(MalformedTests('test_empty_and_half_written_files_wait_then_recover'))),
    ('UNIT-06', 'CSV mất rồi tạo lại được đọc', 'Đọc record mới khi file xuất hiện',
     lambda: one_test(StreamTests('test_missing_file_created_later_is_not_history'))),
]

if __name__ == '__main__': sys.exit(run_suite('unit', CASES))
