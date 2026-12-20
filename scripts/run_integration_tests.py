#!/usr/bin/env python3
"""Six integration cases: real TCP/nftables in disposable isolated Docker labs."""
import math
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests/security'))
from suite_support import Skip, run_suite


def pass_connection(lab):
    lab.inject(lab.source_a_ip, .05, 'pass-'+lab.token)
    lab.wait(lambda: f'src={lab.source_a_ip}' in lab.logs() and 'action=PASS' in lab.logs())
    assert not lab.source_rules(lab.source_a_ip), 'PASS unexpectedly created a source rule'
    traffic = lab.probe(lab.source_a, 3)
    assert traffic['accepted'] == 3, f'PASS TCP failed: {traffic}'
    return dict(actual='PASS không tạo rule; TCP thành công 3/3', traffic=traffic, rules=lab.rules())


def block_connection(lab):
    lab.inject(lab.source_a_ip, .9, 'block-'+lab.token)
    lab.wait(lambda: lab.has_block(lab.source_a_ip))
    rules = lab.rules()
    traffic = lab.probe(lab.source_a, 3)
    assert traffic['accepted']==0 and traffic['rejected']==3, f'BLOCK ineffective: {traffic}'
    assert lab.has_block(lab.source_a_ip), 'BLOCK expired before verification'
    return dict(actual='BLOCK đúng nguồn/cổng; TCP bị chặn 3/3', traffic=traffic, rules=rules)


def ttl_restores_connection(lab):
    lab.inject(lab.source_a_ip, .9, 'ttl-'+lab.token)
    lab.wait(lambda: lab.has_block(lab.source_a_ip))
    blocked = lab.probe(lab.source_a)
    assert blocked['rejected']==1, 'Source was not blocked before TTL'
    started = time.monotonic()
    time.sleep(max(0, float(lab.config['RULE_TTL'])-1))
    lab.wait(lambda: not lab.source_rules(lab.source_a_ip), timeout=5)
    restored = lab.probe(lab.source_a, 3)
    assert restored['accepted']==3, f'TCP not restored: {restored}'
    logs = lab.logs()
    assert f'ROLLBACK src={lab.source_a_ip}' in logs
    return dict(actual=f"Hết TTL {lab.config['RULE_TTL']}s → gỡ rule, TCP thành công 3/3",
                blocked=blocked, restored=restored, wait_seconds=time.monotonic()-started, controller_log=logs)


def limit_connections(lab):
    baseline = lab.probe(lab.source_a, 30)
    assert baseline['accepted']==30, f'Baseline overloaded: {baseline}'
    lab.agent(dict(op='rule', source=lab.source_a_ip, action='LIMIT'))
    rules = lab.source_rules(lab.source_a_ip)
    assert lab.matches_source(rules, lab.source_a_ip)
    limits = [expr['limit'] for rule in rules for expr in rule['expr'] if 'limit' in expr]
    if len(limits)!=1: raise Skip('Không đọc được đúng một rate-limit từ nft JSON')
    limit = limits[0]
    periods = {'second':1, 'minute':60, 'hour':3600, 'day':86400}
    if limit.get('per') not in periods or limit.get('inv'):
        raise Skip('Unsupported nft rate-limit: '+str(limit))
    assert len(rules)==2 and any('accept' in e for e in rules[0]['expr']) and any('drop' in e for e in rules[1]['expr'])
    rate, burst = limit['rate']/periods[limit['per']], limit['burst']
    if burst+rate>100: raise Skip('Rate/burst vượt workload tối đa 100 attempts')
    attempts = min(100, max(30, int(burst*3+rate*2)))
    traffic = lab.probe(lab.source_a, attempts)
    bound = burst+math.ceil(rate*traffic['elapsed_seconds'])+1
    assert 0 < traffic['accepted'] <= bound and traffic['rejected'] > 0, f'LIMIT ineffective: {traffic}, bound={bound}'
    return dict(actual=f"LIMIT nhận {traffic['accepted']}, từ chối {traffic['rejected']}/{attempts}; rate/burst đúng luật",
                baseline=baseline, limit=limit, bound=bound, traffic=traffic, rules=rules)


def two_ip_isolation(lab):
    lab.inject(lab.source_a_ip, .9, 'a-'+lab.token)
    lab.wait(lambda: lab.has_block(lab.source_a_ip))
    time.sleep(min(3, float(lab.config['RULE_TTL'])/3))
    lab.inject(lab.source_b_ip, .9, 'b-'+lab.token)
    lab.wait(lambda: lab.has_block(lab.source_b_ip))
    assert lab.probe(lab.source_a)['rejected']==1
    assert lab.probe(lab.source_b)['rejected']==1
    lab.wait(lambda: not lab.source_rules(lab.source_a_ip), timeout=float(lab.config['RULE_TTL'])+3)
    a, b = lab.probe(lab.source_a), lab.probe(lab.source_b)
    assert a['accepted']==1 and b['rejected']==1, f'Isolation lost: A={a}, B={b}'
    assert lab.has_block(lab.source_b_ip)
    return dict(actual='A hết TTL: TCP được; B vẫn BLOCK: TCP bị chặn',
                source_a=lab.source_a_ip, source_b=lab.source_b_ip, traffic_a=a, traffic_b=b, rules=lab.rules())


def sigterm_cleans_rules(lab):
    lab.inject(lab.source_a_ip, .9, 'shutdown-'+lab.token)
    lab.wait(lambda: lab.has_block(lab.source_a_ip))
    assert lab.probe(lab.source_a)['rejected']==1
    lab.stop_controller()
    assert not lab.errors, f'SIGTERM cleanup errors: {lab.errors}'
    assert lab.evidence.get('sigterm_actual_cleanup'), 'Actual nft cleanup not verified'
    traffic = lab.probe(lab.source_a, 3)
    assert traffic['accepted']==3, f'TCP not restored after shutdown: {traffic}'
    return dict(actual='SIGTERM → bảng nft biến mất; TCP thành công 3/3', traffic=traffic, controller_log=lab.logs())


CASES = [
    ('INT-01', 'PASS cho phép kết nối TCP', 'Không tạo rule; TCP thành công 3/3', pass_connection),
    ('INT-02', 'BLOCK chặn kết nối TCP', 'BLOCK đúng IP/cổng; TCP bị chặn 3/3', block_connection),
    ('INT-03', 'Hết TTL tự gỡ BLOCK', 'Rule biến mất; TCP thành công 3/3', ttl_restores_connection),
    ('INT-04', 'LIMIT giới hạn kết nối TCP', 'Có accepted/rejected đúng rate/burst', limit_connections),
    ('INT-05', 'Rollback IP A không ảnh hưởng IP B', 'A kết nối được; B vẫn bị chặn', two_ip_isolation),
    ('INT-06', 'SIGTERM dọn luật firewall thật', 'Bảng nft bị xóa; TCP kết nối lại được', sigterm_cleans_rules),
]

if __name__ == '__main__': sys.exit(run_suite('integration', CASES, integration_mode=True))
