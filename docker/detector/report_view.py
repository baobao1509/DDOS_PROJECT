"""Demo display only: model decision and actual firewall state stay distinct."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import time

ACTIONS = {'PASS': 'PASS — cho qua', 'LIMIT': 'LIMIT — nghi ngờ', 'BLOCK': 'BLOCK — nghi tấn công'}


class ReportView:
    def __init__(self, target_port=9090):
        self.target_port = target_port
        self.sources = {}
        self.last_shown = time.monotonic()
        self.dirty = False

    def source(self, ip):
        return self.sources.setdefault(ip, {'counts': Counter(), 'invalid': 0,
                                            'last_action': '—', 'last_score': None, 'last_seen': None})

    def observe(self, ip, action, score):
        row = self.source(ip)
        row['counts'][action] += 1
        row.update(last_action=action, last_score=score, last_seen=time.monotonic())
        self.dirty = True

    def invalid(self, ip):
        self.source(ip)['invalid'] += 1
        self.dirty = True

    def show(self, active_rules, force=False):
        now = time.monotonic()
        if not self.dirty or (not force and now-self.last_shown < 5):
            return
        clock = datetime.now(timezone(timedelta(hours=7))).strftime('%H:%M:%S')
        print(f'\n[{clock}] TRẠNG THÁI NGUỒN GỬI — cổng bảo vệ {self.target_port}', flush=True)
        print('─' * 70, flush=True)
        for ip, row in sorted(self.sources.items()):
            age = None if row['last_seen'] is None else max(0, now-row['last_seen'])
            updated = 'chưa có bản ghi hợp lệ' if age is None else f'bản ghi cuối cách {age:.0f}s'
            print(f'IP {ip} | {updated}', flush=True)
            print(f"  MLP mới nhất : {ACTIONS.get(row['last_action'], 'Chưa phân loại')}", flush=True)
            rule = active_rules.get(ip)
            if rule:
                remaining = max(0, rule['expiry']-now)
                state = 'ĐANG CHẶN' if rule['action']=='BLOCK' else 'ĐANG GIỚI HẠN kết nối mới'
                print(f'  Firewall     : {state} | còn khoảng {remaining:.1f}s', flush=True)
                if row['last_action']=='PASS':
                    print('  Giải thích   : bản ghi mới được PASS; luật trước vẫn giữ đến hết TTL.', flush=True)
            else:
                print('  Firewall     : KHÔNG CÓ LUẬT LIMIT/BLOCK của controller cho IP này', flush=True)
            counts = row['counts']
            print(f"  Bản ghi đã xét: PASS {counts['PASS']} | LIMIT {counts['LIMIT']} | BLOCK {counts['BLOCK']} | lỗi dữ liệu {row['invalid']}", flush=True)
            print('─' * 70, flush=True)
        print('Số đếm là bản ghi flow/snapshot tích lũy, không phải số kết nối. MLP không phải nhãn thực tế.', flush=True)
        self.last_shown = now
        self.dirty = False
