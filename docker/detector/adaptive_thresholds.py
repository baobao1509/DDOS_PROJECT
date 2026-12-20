"""Supervised lab threshold adaptation, never unsupervised self-labeling.

Only a controlled client's manifest can supply benign samples. Training and
shadow-validation use distinct flow identities. Model/scaler never update.
"""
import argparse
from collections import deque
import fcntl
import hashlib
import json
import re
from pathlib import Path
import time
import uuid

import numpy as np


def atomic_json(path, data):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def artifact_bindings(model_dir):
    return {name: hashlib.sha256((Path(model_dir)/name).read_bytes()).hexdigest()
            for name in ('mlp_model.keras', 'mlp_scaler.joblib', 'mlp_features.json')}


class AdaptiveThresholds:
    def __init__(self, directory, baseline, bindings, mode='shadow', min_samples=100,
                 min_flows=50, max_block=.5, max_fbr=.015, window=2000, resume_approved=False):
        if mode not in ('shadow', 'apply'):
            raise ValueError('mode phải là shadow/apply')
        if min_samples < 100 or min_flows < 50 or window < min_samples:
            raise ValueError('Cần >=100 snapshots và >=50 flow identities mỗi giai đoạn')
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory/'versions').mkdir(exist_ok=True)
        (self.directory/'labels').mkdir(exist_ok=True)
        self.lock = (self.directory/'controller.lock').open('a')
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.baseline, self.bindings, self.mode = tuple(baseline), bindings, mode
        self.min_samples, self.min_flows, self.window = min_samples, min_flows, window
        self.max_block, self.max_fbr = max_block, max_fbr
        self.training = deque(maxlen=window)
        self.validation = deque(maxlen=window)
        self.candidate = None
        self.active = None
        self.bootstrapped = False
        self.running = True
        self.paused = False
        self.last_control = None
        self.manifest_stamp = None
        self.manifest = None
        self.label_runs = set()
        self.label_sources = set()
        self.tainted_runs = set()
        self.last_status = 0
        self.previous_status = None
        self.session_id = uuid.uuid4().hex
        self.started_ns = time.time_ns()
        self.training_started_ns = None
        try:
            pointer = self.directory/'active.json'
            previous = json.loads(pointer.read_text()) if pointer.exists() else {}
            load_saved = resume_approved or previous.get('accepted') is True
        except BaseException:
            fcntl.flock(self.lock, fcntl.LOCK_UN)
            self.lock.close()
            raise
        if load_saved:
            try:
                record = json.loads((self.directory/'active.json').read_text())
                version = record.get('version', '')
                if not re.fullmatch(r'adapt_[0-9]+_[0-9a-f]{8}', version):
                    raise ValueError('Không có phiên bản adapt đã duyệt để resume')
                saved = json.loads((self.directory/'versions'/(version+'.json')).read_text())
                if (record != saved or record.get('accepted') is not True
                        or record.get('bindings') != bindings
                        or record.get('label_source') != 'operator_controlled_lab_benign'
                        or record.get('validation_snapshots', 0) < min_samples
                        or record.get('validation_flows', 0) < min_flows
                        or record.get('validation_false_block_rate', 1) > max_fbr
                        or not 0 <= record['t_limit'] <= record['t_block'] <= max_block):
                    raise ValueError('Phiên bản khác artifacts/không đủ điều kiện; không tự thay bằng ngưỡng offline')
                self.active, self.bootstrapped = record, True
            except BaseException:
                fcntl.flock(self.lock, fcntl.LOCK_UN)
                self.lock.close()
                raise
        else:
            atomic_json(self.directory/'active.json', dict(version='offline', session_id=self.session_id,
                        bindings=bindings, t_limit=baseline[0], t_block=baseline[1], reason='fresh_session'))
        # Old manifests are never reused as new labels, including on resume.
        self.event('START', mode=mode, baseline=list(baseline),
                   resumed_version=self.active['version'] if self.active else None,
                   note='Tự nạp bộ đã duyệt, đúng model; giữ đến khi có bộ mới đạt kiểm tra hoặc rollback thủ công')
        self.status(force=True)

    @property
    def thresholds(self):
        return (self.active['t_limit'], self.active['t_block']) if self.active else self.baseline

    @property
    def can_enforce(self):
        return self.mode == 'apply' and self.bootstrapped and self.running

    def event(self, kind, **fields):
        event = dict(time_ns=time.time_ns(), session_id=self.session_id, event=kind, **fields)
        with (self.directory/'history.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(event, ensure_ascii=False, allow_nan=False)+'\n')
        print(f"ADAPT {kind}: " + json.dumps(fields, ensure_ascii=False), flush=True)

    def status(self, force=False):
        now = time.monotonic()
        if not force and now-self.last_status < 5:
            return
        self.last_status = now
        phase = 'PAUSED' if self.paused else ('VALIDATING' if self.candidate else 'LEARNING')
        data = dict(session_id=self.session_id, mode=self.mode, phase=phase, running=self.running,
                    enforcing=self.can_enforce, training_snapshots=len(self.training),
                    training_flows=len({k for k, _ in self.training}),
                    validation_snapshots=len(self.validation),
                    validation_flows=len({k for k, _ in self.validation}),
                    min_samples=self.min_samples, min_flows=self.min_flows,
                    active_version=self.active['version'] if self.active else 'offline',
                    t_limit=self.thresholds[0], t_block=self.thresholds[1])
        if data != self.previous_status:
            atomic_json(self.directory/'status.json', data)
            print(f"ADAPT {phase}: train={len(self.training)}/{self.min_samples} snapshots, "
                  f"{data['training_flows']}/{self.min_flows} flows; "
                  f"validation={len(self.validation)}/{self.min_samples}, "
                  f"{data['validation_flows']}/{self.min_flows} flows; "
                  f"version={data['active_version']}; enforcing={self.can_enforce}", flush=True)
            self.previous_status = data

    def tick(self):
        now = time.time_ns()
        if self.training_started_ns is not None and now-self.training_started_ns > 900_000_000_000:
            self.training.clear(); self.validation.clear(); self.candidate = None
            self.training_started_ns = None
            self.event('WINDOW_EXPIRED', note='Hết cửa sổ 15 phút, đợi dữ liệu mới')
        control = self.directory/'control.json'
        if control.exists():
            request = json.loads(control.read_text())
            identity = request['request_id']
            if identity != self.last_control:
                self.last_control = identity
                if request['command'] == 'rollback-offline':
                    self.active = None
                    self.bootstrapped = True
                    self.paused = True
                    self.training.clear(); self.validation.clear(); self.candidate = None
                    self.training_started_ns = None
                    atomic_json(self.directory/'active.json', dict(version='offline', bindings=self.bindings,
                                 t_limit=self.baseline[0], t_block=self.baseline[1], paused=True))
                    self.event('ROLLBACK_OFFLINE', note='Pause học; rule đang active giữ TTL hiện tại')
                elif request['command'] == 'resume':
                    self.paused = False
                    self.event('RESUME')
                else:
                    raise ValueError('Lệnh ADAPT không hợp lệ')
        self.status()

    def trusted(self, row):
        path = self.directory/'labels'/'benign_active.json'
        if not path.exists():
            return False
        stamp = path.stat().st_mtime_ns
        if stamp != self.manifest_stamp:
            data = json.loads(path.read_text())
            if data.get('label_source') != 'operator_controlled_lab_benign':
                raise ValueError('Manifest không có nguồn nhãn benign hợp lệ')
            data['_ports'] = set(data['source_ports'])
            self.manifest, self.manifest_stamp = data, stamp
        data = self.manifest
        now = time.time_ns()
        return (self.started_ns <= data['t0_ns'] <= now <= data['expires_ns']
                and str(row.get('Src IP')) == data['source_ip']
                and str(row.get('Dst IP')) == data['target_ip']
                and int(row.get('Dst Port', -1)) == data['target_port']
                and int(row.get('Protocol', -1)) == 6
                and int(row.get('Src Port', -1)) in data['_ports'])

    def observe(self, row, score, intervened=False):
        if self.paused or not self.trusted(row):
            return
        run_id = self.manifest.get('run_id', 'unspecified')
        if intervened:
            if run_id not in self.tainted_runs:
                self.tainted_runs.add(run_id)
                self.event('LABEL_RUN_PAUSED', run_id=run_id,
                           reason='Source đã chịu firewall; không học từ hiệu ứng rule của chính mình')
            return
        if run_id in self.tainted_runs:
            return
        if not np.isfinite(score) or not 0 <= score <= 1:
            raise ValueError('Score calibration không hợp lệ')
        self.label_runs.add(self.manifest.get('run_id', 'unspecified'))
        self.label_sources.add(self.manifest['source_ip'])
        key = (str(row['Flow ID']), str(row.get('Timestamp', '')))
        if self.candidate is None:
            if self.training_started_ns is None:
                self.training_started_ns = time.time_ns()
            self.training.append((key, float(score)))
            if len(self.training) >= self.min_samples and len({k for k, _ in self.training}) >= self.min_flows:
                scores = np.array([s for _, s in self.training])
                block = float(np.quantile(scores, .99))
                limit = min(float(np.quantile(scores, .95)), block)
                version = 'adapt_'+str(time.time_ns())+'_'+uuid.uuid4().hex[:8]
                self.candidate = dict(version=version, t_limit=limit, t_block=block,
                                      training_keys={k for k, _ in self.training},
                                      training_samples=len(scores), created_ns=time.time_ns(),
                                      training_flows=len({k for k,_ in self.training}),
                                      ties_at_limit=int((scores == limit).sum()),
                                      ties_at_block=int((scores == block).sum()))
                self.event('CANDIDATE', version=version, t_limit=limit, t_block=block,
                           training_snapshots=len(scores), training_flows=len(self.candidate['training_keys']))
                if not 0 <= limit <= block <= self.max_block:
                    self.event('REJECTED', reason='t_block vượt safety cap; không ép ngưỡng', version=version)
                    self.training.clear(); self.candidate = None
                    self.training_started_ns = None
                self.status(force=True)
        else:
            if key in self.candidate['training_keys']:
                return  # cannot validate with the same flow used to choose thresholds
            self.validation.append((key, float(score)))
            if len(self.validation) < self.min_samples or len({k for k, _ in self.validation}) < self.min_flows:
                return
            scores = np.array([s for _, s in self.validation])
            candidate = self.candidate
            fbr = float((scores > candidate['t_block']).mean())
            baseline_fbr = float((scores > self.baseline[1]).mean())
            current_fbr = float((scores > self.thresholds[1]).mean())
            passed = fbr <= self.max_fbr and fbr <= min(baseline_fbr, current_fbr)
            record = {k:v for k,v in candidate.items() if k != 'training_keys'}
            record.update(bindings=self.bindings, session_id=self.session_id, accepted=passed,
                          approved_ns=time.time_ns(),
                          current_false_block_rate_same_validation=current_fbr,
                          label_source='operator_controlled_lab_benign',
                          label_runs=sorted(self.label_runs), benign_sources=sorted(self.label_sources),
                          validation_snapshots=len(scores), validation_flows=len({k for k,_ in self.validation}),
                          validation_false_block_rate=fbr, offline_false_block_rate_same_validation=baseline_fbr,
                          validation_limit_or_block_rate=float((scores > candidate['t_limit']).mean()),
                          quantile_method='linear', max_block=self.max_block, max_fbr=self.max_fbr,
                          limitation='Snapshot-level lab validation; no guarantee of attack recall or production FPR')
            atomic_json(self.directory/'versions'/(candidate['version']+'.json'), record)
            if passed:
                self.active = record
                self.bootstrapped = True
                atomic_json(self.directory/'active.json', record)
            self.event('ACTIVATED' if passed and self.mode == 'apply' else ('SHADOW_APPROVED' if passed else 'REJECTED'),
                       version=record['version'], t_limit=record['t_limit'], t_block=record['t_block'],
                       validation_fbr=fbr, offline_fbr=baseline_fbr)
            self.training.clear(); self.validation.clear(); self.candidate = None
            self.training_started_ns = None
            self.status(force=True)

    def close(self):
        if self.lock.closed:
            return
        self.running = False
        self.status(force=True)
        if not self.lock.closed:
            fcntl.flock(self.lock, fcntl.LOCK_UN)
            self.lock.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Điều khiển adaptation lab')
    parser.add_argument('command', choices=['status', 'rollback-offline', 'resume'])
    parser.add_argument('--directory', type=Path, default=Path('/experiment_results/live_adapt'))
    args = parser.parse_args()
    if args.command == 'status':
        data = json.loads((args.directory/'status.json').read_text())
        with (args.directory/'controller.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                running = False
                fcntl.flock(lock, fcntl.LOCK_UN)
            except BlockingIOError:
                running = True
        data['running'] = running
        data['enforcing'] = bool(data.get('enforcing')) and running
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        args.directory.mkdir(parents=True, exist_ok=True)
        atomic_json(args.directory/'control.json', dict(request_id=uuid.uuid4().hex, command=args.command))
        print('Đã gửi lệnh:', args.command)
