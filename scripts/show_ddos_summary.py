import csv
import math
import statistics
from pathlib import Path

FILE = Path('results/live_experiments.csv')
DETECTION_TARGET = 5000.0
MITIGATION_TARGET = 10000.0

def percentile(values, q):
    values = sorted(values)
    if not values:
        return None
    pos = (len(values) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)

def fmt(v):
    return f'{v:,.2f}'

if not FILE.exists():
    raise SystemExit(f'Không tìm thấy {FILE}. Hãy chạy từ thư mục ~/ddos-project.')

with FILE.open(newline='', encoding='utf-8-sig') as f:
    records = list(csv.DictReader(f))

required = ['experiment_id','source_ip','first_action','detection_delay_ms','mitigation_ms','total_response_ms']
if records and any(c not in records[0] for c in required):
    raise SystemExit('CSV thiếu cột cần thiết: ' + ', '.join(c for c in required if c not in records[0]))

rows=[]
seen=set()
invalid=[]
for line, r in enumerate(records, start=2):
    eid=r['experiment_id'].strip()
    if not eid or eid in seen:
        invalid.append((line, 'ID trống hoặc trùng', eid))
        continue
    seen.add(eid)
    try:
        d=float(r['detection_delay_ms']); m=float(r['mitigation_ms']); t=float(r['total_response_ms'])
        if not all(math.isfinite(x) and x >= 0 for x in (d,m,t)):
            raise ValueError('duration không hợp lệ')
    except (ValueError, TypeError) as e:
        invalid.append((line,str(e),eid))
        continue
    rows.append(dict(id=eid, ip=r['source_ip'], action=r['first_action'], d=d, m=m, t=t))

print('\n' + '='*91)
print('                  BÁO CÁO THỰC NGHIỆM DDoS — LIVE CONTROLLER')
print('='*91)
print(f'Tổng record CSV: {len(records)} | Experiment hợp lệ: {len(rows)} | Record lỗi/trùng: {len(invalid)}')
print('Mục tiêu: Detection <= 5,000 ms | Mitigation <= 10,000 ms')
print('-'*91)
print(f'{"STT":>3}  {"ID (rút gọn)":<16} {"Nguồn":<13} {"Action":<7} {"Detection":>12} {"Mitigation":>12} {"Kết quả":>9}')
print('-'*91)
for i,r in enumerate(rows,1):
    ok=r['d']<=DETECTION_TARGET and r['m']<=MITIGATION_TARGET
    print(f'{i:>3}  {r["id"][:16]:<16} {r["ip"]:<13} {r["action"]:<7} {fmt(r["d"]):>12} {fmt(r["m"]):>12} {"PASS" if ok else "FAIL":>9}')
print('-'*91)
if rows:
    for label,key,limit in [('Detection','d',DETECTION_TARGET),('Mitigation','m',MITIGATION_TARGET),('Tổng phản ứng','t',None)]:
        vals=[r[key] for r in rows]
        passes=sum(v<=limit for v in vals) if limit is not None else None
        print(f'{label:<16} median={fmt(statistics.median(vals)):>10} ms | min={fmt(min(vals)):>10} | max={fmt(max(vals)):>10} | P95={fmt(percentile(vals,.95)):>10}' + (f' | PASS {passes}/{len(vals)}' if passes is not None else ''))
    fails=[r for r in rows if r['d']>DETECTION_TARGET or r['m']>MITIGATION_TARGET]
    print('\nKẾT LUẬN')
    print(f'- PASS cả hai chỉ tiêu: {len(rows)-len(fails)}/{len(rows)} ({100*(len(rows)-len(fails))/len(rows):.1f}%)')
    print(f'- Detection quá 5 giây: {sum(r["d"]>DETECTION_TARGET for r in rows)} lần')
    print(f'- Mitigation quá 10 giây: {sum(r["m"]>MITIGATION_TARGET for r in rows)} lần')
    if fails:
        print('- Experiment không đạt:')
        for r in fails:
            print(f'  {r["id"]}: {fmt(r["d"])} ms detection, {fmt(r["m"])} ms mitigation')
    print('\nLƯU Ý: CSV không chứa workload/threshold version cho từng run;')
    print('10 ID khác nhau chưa đủ chứng minh 10 lần chạy cùng cấu hình.')
if invalid:
    print('\nRECORD BỊ LOẠI:')
    for line, reason, eid in invalid:
        print(f'  dòng {line}: {reason} ({eid})')
print('='*91)
