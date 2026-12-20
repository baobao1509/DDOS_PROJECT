"""First-response measurement only; no model or firewall changes."""
import csv
from datetime import datetime, timedelta, timezone
import fcntl
import json
from pathlib import Path
import re

COLUMNS = ["experiment_id", "source_ip", "target_port", "t0_ns", "t1_ns", "t2_ns",
           "first_action", "first_score", "detection_delay_ms", "mitigation_ms",
           "total_response_ms", "detection_target_pass", "mitigation_target_pass"]


class ExperimentMeasurement:
    def __init__(self, directory, results_path, report=False):
        self.report = report
        self.directory = Path(directory)
        self.results_path = Path(results_path)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.claimed = set()
        self.skip_logged = set()
        self.results_path.parent.mkdir(parents=True, exist_ok=True)
        with self.results_path.open("a+", newline="", encoding="utf-8") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            stream.seek(0, 2)
            if stream.tell() == 0:
                csv.DictWriter(stream, fieldnames=COLUMNS).writeheader()

    def begin(self, row, action, score, t1_ns, already_active=False, policy=None):
        """Claim first matching LIMIT/BLOCK before attempting enforcement."""
        if action not in {"LIMIT", "BLOCK"}:
            return None
        marker = self.directory / "active.json"
        if not marker.exists():
            return None
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            experiment_id = data["experiment_id"]
            if not isinstance(experiment_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", experiment_id):
                raise ValueError("experiment_id không hợp lệ")
            if experiment_id in self.claimed:
                return self.skip(experiment_id, "first_response_already_claimed", row)
            if (self.directory / f"{experiment_id}.observation.json").exists():
                return self.skip(experiment_id, "experiment_already_closed", row)
            checks = (
                (str(row["Src IP"]) == data["source_ip"], "source_ip_mismatch"),
                (int(row["Dst Port"]) == data["target_port"], "target_port_mismatch"),
                (str(row["Dst IP"]) == data["target_ip"], "target_ip_mismatch"),
                (int(row["Protocol"]) == 6, "not_tcp"),
                (int(row["Src Port"]) in data["source_ports"], "source_port_not_in_experiment"),
            )
            for matches, reason in checks:
                if not matches:
                    return self.skip(experiment_id, reason, row)
            if type(data["t0_ns"]) is not int or data["t0_ns"] <= 0:
                raise ValueError("T0 phải là Unix time_ns hợp lệ")
            if t1_ns < data["t0_ns"]:
                raise ValueError("T1 < T0: clock/marker không hợp lệ; không ghi metric")
            event = {k: data[k] for k in ("experiment_id", "source_ip", "target_port", "t0_ns")}
            event.update(t1_ns=t1_ns, first_action=action, first_score=float(score), status="pending_enforcement")
            if policy:
                event.update({k: policy[k] for k in ('threshold_version', 't_limit', 't_block')})
            path = self.directory / f"{experiment_id}.response.json"
            # Exclusive create makes a first decision survive restarts/failures.
            try:
                with path.open("x", encoding="utf-8") as stream:
                    json.dump(event, stream, indent=2)
            except FileExistsError:
                self.claimed.add(experiment_id)
                return None
            self.claimed.add(experiment_id)
            if already_active:
                self.fail(event, "Guard đã active trước first response; experiment không hợp lệ")
                return None
            return event
        except (ValueError, KeyError, TypeError, OSError) as exc:
            print(f"MEASUREMENT ERROR: {exc}", flush=True)
            return None

    def skip(self, experiment_id, reason, row):
        # Log each reason once per experiment to keep continuous output readable.
        key = (experiment_id, reason)
        if not self.report and key not in self.skip_logged:
            self.skip_logged.add(key)
            print(f"MEASUREMENT SKIP experiment_id={experiment_id} reason={reason} "
                  f"src={row.get('Src IP')}:{row.get('Src Port')} "
                  f"dst={row.get('Dst IP')}:{row.get('Dst Port')}", flush=True)
        return None

    def fail(self, event, reason):
        if event is None:
            return
        event = {**event, "status": "enforcement_failed", "error": str(reason)}
        self._save_event(event)
        print(f"EXPERIMENT {event['experiment_id']}: không có T2 thành công: {reason}", flush=True)

    def _save_event(self, event):
        path = self.directory / f"{event['experiment_id']}.response.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(event, indent=2, ensure_ascii=False), encoding="utf-8")
        temporary.replace(path)

    def complete(self, event, t2_ns):
        if event is None:
            return
        if t2_ns < event["t1_ns"]:
            self.fail(event, "T2 < T1: wall clock đi lùi; không ghi metric")
            return
        record = {k: event[k] for k in COLUMNS if k in event}
        record.update(
            t2_ns=t2_ns,
            detection_delay_ms=(event["t1_ns"] - event["t0_ns"]) / 1_000_000,
            mitigation_ms=(t2_ns - event["t1_ns"]) / 1_000_000,
            total_response_ms=(t2_ns - event["t0_ns"]) / 1_000_000,
        )
        record["detection_target_pass"] = record["detection_delay_ms"] <= 5000
        record["mitigation_target_pass"] = record["mitigation_ms"] <= 10000
        self.results_path.parent.mkdir(parents=True, exist_ok=True)
        with self.results_path.open("a+", newline="", encoding="utf-8") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            stream.seek(0)
            reader = csv.DictReader(stream)
            existing = list(reader)
            if reader.fieldnames is not None and reader.fieldnames != COLUMNS:
                raise ValueError("CSV measurement có schema khác; không overwrite")
            if any(r["experiment_id"] == event["experiment_id"] for r in existing):
                return
            stream.seek(0, 2)
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            if stream.tell() == 0:
                writer.writeheader()
            writer.writerow(record)
            stream.flush()
        policy = {k:event[k] for k in ('threshold_version', 't_limit', 't_block') if k in event}
        self._save_event({**record, **policy, "status": "complete"})
        if self.report:
            print("\n" + "=" * 70, flush=True)
            print("KẾT QUẢ THỜI GIAN PHẢN ỨNG — lần đầu LIMIT/BLOCK", flush=True)
            print(f"IP {record['source_ip']} → cổng {record['target_port']} | Phản ứng: {record['first_action']}", flush=True)
            print(f"  Phát hiện     (T0 → T1): {record['detection_delay_ms']:.3f} ms | mục tiêu ≤5000 ms: {'ĐẠT' if record['detection_target_pass'] else 'CHƯA ĐẠT'}", flush=True)
            print(f"  Cài luật      (T1 → T2): {record['mitigation_ms']:.3f} ms | mục tiêu ≤10000 ms: {'ĐẠT' if record['mitigation_target_pass'] else 'CHƯA ĐẠT'}", flush=True)
            print(f"  Tổng phản ứng (T0 → T2): {record['total_response_ms']:.3f} ms", flush=True)
            print("T0: bắt đầu phát traffic | T1: quyết định đầu tiên | T2: cài luật xong", flush=True)
            print(f"Mã thử nghiệm: {record['experiment_id']}", flush=True)
            print(f"Đã lưu: {self.results_path}", flush=True)
            print("=" * 70 + "\n", flush=True)
        else:
            print("\n" + "=" * 76, flush=True)
            print(f"EXPERIMENT {record['experiment_id']} | FIRST RESPONSE", flush=True)
            if policy:
                print(f"Policy: {policy['threshold_version']} | t_limit={policy['t_limit']:.10g} | t_block={policy['t_block']:.10g}", flush=True)
            print(f"Nguồn: {record['source_ip']} → port {record['target_port']} | "
                  f"Action: {record['first_action']} | Điểm nghi ngờ: {record['first_score']:.8g}", flush=True)
            tz = timezone(timedelta(hours=7))
            for key, label in (("t0_ns", "T0 attacker bắt đầu (đọc từ marker)"),
                               ("t1_ns", "T1 controller first LIMIT/BLOCK"),
                               ("t2_ns", "T2 nftables áp rule xong")):
                ns = record[key]
                clock = datetime.fromtimestamp(ns // 1_000_000_000, tz).strftime("%H:%M:%S")
                clock += f".{(ns % 1_000_000_000) // 1_000_000:03d}"
                if not self.report:
                    print(f"{label:<38} {clock} UTC+07 | ns={ns}", flush=True)
            print("-" * 76, flush=True)
            print(f"Detection  T0→T1: {record['detection_delay_ms']:>10.3f} ms "
                  f"| target ≤5000 ms  | {'PASS' if record['detection_target_pass'] else 'FAIL'}", flush=True)
            print(f"Mitigation T1→T2: {record['mitigation_ms']:>10.3f} ms "
                  f"| target ≤10000 ms | {'PASS' if record['mitigation_target_pass'] else 'FAIL'}", flush=True)
            print(f"Tổng       T0→T2: {record['total_response_ms']:>10.3f} ms", flush=True)
            print(f"Đã append: {self.results_path}", flush=True)
            print("=" * 76 + "\n", flush=True)

    def close(self, observation_end_ns):
        marker = self.directory / "active.json"
        if not marker.exists():
            return
        data = json.loads(marker.read_text(encoding="utf-8"))
        experiment_id = data["experiment_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", experiment_id):
            raise ValueError("experiment_id không hợp lệ")
        response = self.directory / f"{experiment_id}.response.json"
        if response.exists():
            return
        report = {"experiment_id": experiment_id, "t0_ns": data["t0_ns"],
                  "observation_end_ns": observation_end_ns,
                  "status": "no_first_response_observed", "t1_ns": None, "t2_ns": None,
                  "detection_target_pass": None, "mitigation_target_pass": None}
        path = self.directory / f"{experiment_id}.observation.json"
        if not path.exists():
            path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"EXPERIMENT {experiment_id}: NO FIRST RESPONSE observed until {observation_end_ns}; "
              "T1/T2 và target checks chưa xác định; không ghi metric giả.", flush=True)
