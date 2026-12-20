#!/usr/bin/env python3
"""Seven security test cases with temporary fixtures/mocks; no Docker required."""
import contextlib
import io
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests/security'), str(ROOT/'tests'), str(ROOT/'docker/detector')]
from suite_support import run_suite, one_test
import live_controller as c
from test_safety import row, FEATURES, OutOfLabTests, ProcessTests
from test_adaptive_thresholds import AdaptiveTests


def invalid_feature(value=None, missing=False):
    import pandas as pd
    frame = pd.DataFrame([row()])
    if missing:
        frame = frame.drop(columns=[FEATURES[0]])
    else:
        frame[FEATURES[0]] = value
    with patch.object(c.subprocess, 'run') as nft, contextlib.redirect_stdout(io.StringIO()):
        if missing:
            try:
                c.prepare_batch(frame, FEATURES, c.RecentSnapshots())
            except ValueError:
                pass
            else:
                raise AssertionError('Missing column was accepted')
        else:
            flows, x = c.prepare_batch(frame, FEATURES, c.RecentSnapshots())
            assert flows.empty and x.empty, 'Invalid feature was accepted'
        nft.assert_not_called()
    return dict(actual='Từ chối dữ liệu; không gọi nftables', input=str(value), missing=missing)


def nonfinite():
    outcomes = [invalid_feature(value) for value in (float('nan'), float('inf'), float('-inf'))]
    return dict(actual='NaN, +Inf, -Inf đều bị loại; không gọi nftables', variants=outcomes)


def unapproved_candidate():
    # Reuse the adaptive test fixture setup; only this one safety condition is asserted.
    case = AdaptiveTests()
    try:
        case.setUp()
        case.train()
        assert case.a.candidate is not None, 'No candidate produced in fixture'
        assert case.a.active is None and not case.a.can_enforce, 'Unapproved candidate can enforce'
    finally:
        if not case.doCleanups():
            raise AssertionError("Adaptive fixture cleanup failed")
    return dict(actual='Có candidate; chưa duyệt → can_enforce=False', state='temporary fixture only')


CASES = [
    ('SEC-01', 'Thiếu feature không được đưa vào quyết định', 'Từ chối, không gọi firewall', lambda: invalid_feature(missing=True)),
    ('SEC-02', 'NaN/Inf không được đưa vào quyết định', 'Loại dòng, không gọi firewall', nonfinite),
    ('SEC-03', 'Feature chứa chữ không được chấp nhận', 'Loại dòng, không gọi firewall', lambda: invalid_feature('not-a-number')),
    ('SEC-04', 'IP ngoài lab bị chặn trước khi gọi nft', 'ValueError; không gọi nftables',
     lambda: one_test(OutOfLabTests('test_guard_rejects_before_any_nft_invocation'))),
    ('SEC-05', 'Nguồn/port không tin cậy không được học', 'Training nhận 0 mẫu',
     lambda: one_test(AdaptiveTests('test_unknown_source_or_unreserved_port_never_learns'))),
    ('SEC-06', 'Ngưỡng chưa duyệt không được enforce', 'can_enforce=False', unapproved_candidate),
    ('SEC-07', 'Controller phục hồi khi sensor xuất hiện lại', 'Process còn chạy và phân loại được',
     lambda: one_test(ProcessTests('test_missing_sensor_recovers_and_decides_after_creation'))),
]

if __name__ == '__main__': sys.exit(run_suite('security', CASES))
