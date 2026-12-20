import argparse
from collections import OrderedDict
import os
from datetime import datetime, timedelta, timezone
import json
import hashlib
from pathlib import Path
import signal
import time
import ipaddress
import subprocess
import joblib
import numpy as np
import pandas as pd

CSV_PATH = "/host_tmp/cic_live_current_flows.csv"
MODEL_DIR = Path("/models")

TARGET_PORT = 9090
LAB_NETWORK = ipaddress.ip_network("172.24.0.0/16")


POLL_SECONDS = 0.1
RULE_TTL = 10.0

TABLE = "ddos_guard"
REPORT_MODE = False

COLUMN_MAP = {
    "Total Fwd Packets": "Total Fwd Packet",
    "Total Backward Packets": "Total Bwd packets",
    "Total Length of Fwd Packets": "Total Length of Fwd Packet",
    "Total Length of Bwd Packets": "Total Length of Bwd Packet",

    "Min Packet Length": "Packet Length Min",
    "Max Packet Length": "Packet Length Max",

    "Avg Fwd Segment Size": "Fwd Segment Size Avg",
    "Avg Bwd Segment Size": "Bwd Segment Size Avg",

    "Init_Win_bytes_forward": "FWD Init Win Bytes",
    "Init_Win_bytes_backward": "Bwd Init Win Bytes",

    "act_data_pkt_fwd": "Fwd Act Data Pkts",
    "min_seg_size_forward": "Fwd Seg Size Min",

    "CWE Flag Count": "CWR Flag Count",
}


def log(*values, **kwargs):
    if REPORT_MODE and str(values[0] if values else "").startswith(("SKIP ", "SUMMARY ", "TensorFlow:")):
        return
    if REPORT_MODE and values:
        message = str(values[0])
        if message.startswith("ENFORCED "):
            fields = dict(part.split("=", 1) for part in message.split()[1:] if "=" in part)
            action = fields.get('action')
            text = "ĐÃ CHẶN" if action == "BLOCK" else "ĐÃ GIỚI HẠN"
            values = (f"{text} | IP {fields.get('src')} | cài luật {fields.get('mitigation_ms')} ms | TTL {RULE_TTL:g}s",)
        elif message.startswith("ROLLBACK src="):
            source = message.split("src=", 1)[1].split()[0]
            values = (f"ĐÃ GỠ LUẬT | IP {source} | hết TTL; bản ghi nghi tấn công mới có thể tạo luật lại",)
    clock = datetime.now(timezone(timedelta(hours=7))).strftime("%H:%M:%S.%f")[:-3]
    print(f"[{clock} UTC+07]", *values, **kwargs)


class FlowLog:
    """Group repeated display lines only; every snapshot is still inferred."""
    def __init__(self, verbose=False):
        self.verbose = verbose
        self.previous = {}

    def emit(self, event, source, state, message):
        if REPORT_MODE:
            return
        now = time.monotonic()
        key = (event, source)
        previous = self.previous.get(key)
        if (not self.verbose and previous is not None
                and previous[0] == state and now - previous[1] < 5):
            previous[2] += 1
            return
        if previous is not None and previous[2]:
            log(f"SUMMARY {event} src={source}: gom {previous[2]} dòng lặp (vẫn xử lý mọi flow)", flush=True)
        log(message, flush=True)
        self.previous[key] = [state, now, 0]

    def finish(self):
        if REPORT_MODE:
            return
        for (event, source), (_, _, count) in self.previous.items():
            if count:
                log(f"SUMMARY {event} src={source}: gom {count} dòng lặp (vẫn xử lý mọi flow)", flush=True)


def snapshot_key(row, features):
    # A final flow can have the same duration but different flags/counts from
    # an earlier partial snapshot. Deduplicate the actual input values instead.
    values = tuple(str(row.get(COLUMN_MAP.get(f, f), "<missing>")) for f in features)
    digest = hashlib.sha256(repr(values).encode("utf-8")).digest()
    return str(row.get("Flow ID", "")), str(row.get("Timestamp", "")), digest


def decide_action(score, t_limit, t_block):
    if score > t_block:
        return "BLOCK"
    elif score > t_limit:
        return "LIMIT"
    return "PASS"


def safe_source_ip(value):
    try:
        ip = ipaddress.ip_address(str(value))
        return ip in LAB_NETWORK
    except ValueError:
        return False


def reset_guard():
    subprocess.run(
        ["nft", "delete", "table", "inet", TABLE],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def run_nft(*args):
    subprocess.run(
        ["nft", *args],
        check=True,
    )


def create_guard_chain():
    # Called once at startup. Individual IP updates never reset this table.
    run_nft("add", "table", "inet", TABLE)


def source_chain(source_ip):
    if not safe_source_ip(source_ip):
        raise ValueError(f"IP ngoài lab: {source_ip}")
    return "src_" + str(ipaddress.IPv4Address(source_ip)).replace(".", "_")


def run_nft_batch(commands):
    # nft -f applies the batch atomically; no shell or unvalidated CSV text.
    subprocess.run(["nft", "-f", "-"], input="\n".join(commands) + "\n",
                   text=True, check=True)


def apply_source_rule(source_ip, action):
    chain = source_chain(source_ip)
    prefix = f"ip saddr {ipaddress.IPv4Address(source_ip)} tcp dport {TARGET_PORT}"
    commands = [
        f"add chain inet {TABLE} {chain} {{ type filter hook input priority 0; policy accept; }}",
        f"flush chain inet {TABLE} {chain}",
    ]
    if action == "LIMIT":
        # 5/sec burst 5 is a demo parameter; each IP has its own rate bucket.
        commands += [
            f"add rule inet {TABLE} {chain} {prefix} ct state new limit rate 5/second burst 5 packets accept",
            f"add rule inet {TABLE} {chain} {prefix} ct state new drop",
        ]
    elif action == "BLOCK":
        commands += [f"add rule inet {TABLE} {chain} {prefix} drop"]
    else:
        raise ValueError(f"Action không hợp lệ: {action}")
    run_nft_batch(commands)


def remove_source_rule(source_ip):
    chain = source_chain(source_ip)
    run_nft_batch([f"flush chain inet {TABLE} {chain}", f"delete chain inet {TABLE} {chain}"])


def apply_limit(source_ip):
    apply_source_rule(source_ip, "LIMIT")


def apply_block(source_ip):
    apply_source_rule(source_ip, "BLOCK")


def load_mlp(model_dir):
    from sklearn.preprocessing import StandardScaler
    import tensorflow as tf

    paths = [model_dir / name for name in (
        "mlp_model.keras", "mlp_scaler.joblib", "mlp_features.json", "mlp_v2_summary.json")]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    features = json.loads(paths[2].read_text(encoding="utf-8"))
    if (not isinstance(features, list) or len(features) != 65
            or not all(isinstance(f, str) for f in features) or len(set(features)) != 65):
        raise ValueError("mlp_features.json phải chứa 65 tên feature duy nhất")
    forbidden = {"Source Port", "Destination Port", "Inbound", "Timestamp",
                 "label_raw", "family", "src_file", "y"}
    if forbidden.intersection(features):
        raise ValueError("Feature artifact chứa cột ngoài Set A")
    scaler = joblib.load(paths[1])
    if not isinstance(scaler, StandardScaler) or scaler.n_features_in_ != 65:
        raise ValueError("Cần StandardScaler đã fit trên 65 features")
    if not hasattr(scaler, "feature_names_in_") or list(scaler.feature_names_in_) != features:
        raise ValueError("Thứ tự features của scaler khác mlp_features.json")
    summary = json.loads(paths[3].read_text(encoding="utf-8"))
    rows = [r for r in summary["v2"] if r["observation_fraction"] == 0.10]
    if len(rows) != 1:
        raise ValueError("Cần đúng một cấu hình MLP v2 observation=10%")
    t_limit, t_block = float(rows[0]["t_limit"]), float(rows[0]["t_block"])
    if not (np.isfinite([t_limit, t_block]).all() and 0 <= t_limit <= t_block <= 1):
        raise ValueError("MLP thresholds không hợp lệ")
    model = tf.keras.models.load_model(paths[0], compile=False)
    if tuple(model.input_shape[1:]) != (65,) or tuple(model.output_shape[1:]) != (1,):
        raise ValueError("Model phải nhận 65 features và trả một score")
    if getattr(model.layers[-1].activation, "__name__", None) != "sigmoid":
        raise ValueError("Output model phải là sigmoid")
    log(f"TensorFlow: {tf.__version__}", flush=True)
    return model, scaler, features, t_limit, t_block


def predict_scores(model, scaler, frame):
    # Same saved scaler/model and float32 input; no fitting or second sigmoid.
    scaled = scaler.transform(frame).astype(np.float32)
    if not np.isfinite(scaled).all():
        raise ValueError("NaN/Inf sau scaler.transform/cast float32")
    scores = model(scaled, training=False).numpy().reshape(-1)
    if len(scores) != len(frame) or not np.isfinite(scores).all() or ((scores < 0) | (scores > 1)).any():
        raise ValueError("Điểm nghi ngờ không hợp lệ")
    return scores


def predict_score(model, scaler, frame):
    return float(predict_scores(model, scaler, frame)[0])


class RecentSnapshots:
    def __init__(self, capacity=100000):
        self.keys = OrderedDict()
        self.capacity = capacity

    def __contains__(self, key):
        if key in self.keys:
            self.keys.move_to_end(key)
            return True
        return False

    def add(self, key):
        self.keys[key] = None
        if len(self.keys) > self.capacity:
            self.keys.popitem(last=False)


def prepare_batch(flows, features, seen, report=None):
    required = {"Flow ID", "Src IP", "Dst Port", "Flow Duration"}
    required.update(COLUMN_MAP.get(f, f) for f in features)
    missing = required - set(flows.columns)
    if missing:
        raise ValueError(f"CSV thiếu cột: {sorted(missing)}")
    accepted = []
    for index, row in flows.iterrows():
        if not safe_source_ip(str(row["Src IP"])):
            continue
        key = snapshot_key(row, features)
        if key in seen:
            continue
        seen.add(key)
        accepted.append(index)
    flows = flows.loc[accepted].copy()
    if flows.empty:
        return flows, pd.DataFrame(columns=features)
    x = flows[[COLUMN_MAP.get(f, f) for f in features]].copy()
    x.columns = features
    x = x.apply(pd.to_numeric, errors="coerce")
    valid = np.isfinite(x.to_numpy(dtype=float)).all(axis=1)
    for index in flows.index[~valid]:
        source = str(flows.at[index, "Src IP"])
        if report:
            report.invalid(source)
        log(f"SKIP src={source} NaN/Inf (không zero-fill)", flush=True)
    return flows.loc[valid], x.loc[valid]


def stop_controller(signum, frame):
    # Docker stop gửi SIGTERM: đi qua finally để cleanup như Ctrl+C.
    raise KeyboardInterrupt


def main():
    global REPORT_MODE
    parser = argparse.ArgumentParser(description="Live MLP v2 controller")
    parser.add_argument("--dry-run", action="store_true", help="Không gọi nftables")
    parser.add_argument("--once", action="store_true", help="Xử lý snapshot hiện tại một lần (chỉ dry-run)")
    parser.add_argument("--csv", default=CSV_PATH)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--measure-experiments", action="store_true",
                        help="Ghi first response từ shared experiment marker")
    parser.add_argument("--verbose", action="store_true", help="In mọi DECISION/KEEP, không gom dòng lặp")
    parser.add_argument("--report", action="store_true", help="Bảng gọn theo IP và thời gian experiment")
    parser.add_argument("--adapt", choices=["shadow", "apply"], help="Adapt bằng benign lab đã xác nhận")
    parser.add_argument("--adapt-dir", type=Path, default=Path("/experiment_results/live_adapt"))
    parser.add_argument("--adapt-resume", action="store_true", help="Yêu cầu có bản adapt đã duyệt, đúng model (mặc định tự nạp nếu có)")
    args = parser.parse_args()
    if args.adapt_resume and not args.adapt:
        parser.error("--adapt-resume yêu cầu --adapt shadow/apply")
    if args.adapt and args.once:
        parser.error("Adapt chỉ nhận traffic mới, không dùng --once/replay")
    if args.adapt == "shadow" and args.measure_experiments:
        parser.error("Adapt shadow không có enforcement T2; bỏ --measure-experiments")
    firewall_enabled = not args.dry_run and args.adapt != "shadow"
    if args.report and args.verbose:
        parser.error("Chọn --report hoặc --verbose")
    REPORT_MODE = args.report
    report = None
    if args.report:
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
        from report_view import ReportView
        report = ReportView(target_port=TARGET_PORT)
    flow_log = FlowLog(args.verbose)
    if args.once and not args.dry_run:
        parser.error("--once chỉ dùng cùng --dry-run")
    if args.measure_experiments and args.dry_run:
        parser.error("Measurement T2 yêu cầu enforcement thật, không dùng --dry-run")
    measurement = None
    if args.measure_experiments:
        from experiment_measurement import ExperimentMeasurement
        measurement = ExperimentMeasurement("/experiment_results/live_experiments", "/experiment_results/live_experiments.csv", report=args.report)
    signal.signal(signal.SIGTERM, stop_controller)
    model, scaler, features, t_limit, t_block = load_mlp(args.model_dir)
    adaptive = None
    if args.adapt:
        from adaptive_thresholds import AdaptiveThresholds, artifact_bindings
        adaptive = AdaptiveThresholds(args.adapt_dir, (t_limit, t_block), artifact_bindings(args.model_dir),
                                      mode=args.adapt, resume_approved=args.adapt_resume)
        t_limit, t_block = adaptive.thresholds
        if adaptive.bootstrapped:
            log(f"ADAPT RESUMED: version={adaptive.active['version']} | enforcement={adaptive.can_enforce}", flush=True)
        else:
            log("ADAPT: học từ manifest benign; warmup/shadow KHÔNG áp rule. "
                "Chỉ chạy attacker sau ACTIVATED (apply mode).", flush=True)
    if args.report:
        log("=== LIVE MLP — BÁO CÁO ===", flush=True)
        log("MODE: ADAPT "+args.adapt if adaptive else
            ("MODE: DRY RUN (không áp rule)" if args.dry_run else "MODE: LIVE (áp rule nftables)"))
        log(f"MLP | 65 features + StandardScaler | {'ADAPT LAB' if adaptive else 'v2 offline 10%'} | port {TARGET_PORT} | TTL {RULE_TTL:g}s")
        log(f"t_limit={t_limit:.10g} | t_block={t_block:.10g} | score không phải calibrated probability")
        log("Mỗi ~5 giây: trạng thái từng IP. MLP = phân loại; Firewall = luật đang áp dụng. Thời gian chỉ hiện khi có experiment khớp.")
    else:
        log("\n=== LIVE MLP CONTROLLER ===", flush=True)
        log(f"Model: MLP ({args.model_dir / 'mlp_model.keras'})")
        log(f"Features: {len(features)} ({args.model_dir / 'mlp_features.json'})")
        log(f"Preprocessing: StandardScaler loaded from training artifact ({args.model_dir / 'mlp_scaler.joblib'})")
        log("Decision: ADAPT LAB" if adaptive else "Decision: MLP v2 offline 10%")
        log(f"MLP v2 thresholds: t_limit={t_limit:.17g}; t_block={t_block:.17g}")
        log(f"Target port: {TARGET_PORT}; Rule TTL: {RULE_TTL} seconds")
        log("Enforcement: nftables / inet ddos_guard")
        log("LIMIT 5/sec burst 5: enforcement demo parameter, không phải threshold MLP")
        log("Multi-source: chain, rate bucket và TTL riêng từng IP; measurement chỉ theo marker attack")
        log("mitigation_ms: decision → enforcement completed, không phải detection delay")
        log(f"MODE: {'DRY RUN (không gọi nftables)' if args.dry_run else 'LIVE'}", flush=True)
        if measurement:
            log("Measurement: Unix time.time_ns; marker=/experiment_results/live_experiments/active.json; "
                  "CSV=/experiment_results/live_experiments.csv; correlate source IP/ports + target IP/port", flush=True)


        log("Log gọn: gom DECISION/KEEP lặp trong 5 giây; --verbose để xem mọi snapshot.", flush=True)

    seen = RecentSnapshots()
    batches = rows_received = 0
    read_seconds = inference_seconds = 0.0
    decision_count = 0

    # Mỗi IP lưu:
    # {
    #     "action": "LIMIT" hoặc "BLOCK",
    #     "expiry": thời điểm hết TTL
    # }
    active_rules = {}

    if not args.report:
        log(f"Target port: {TARGET_PORT}")
        log(f"Allowed lab network: {LAB_NETWORK}")
        log(f"Rule TTL: {RULE_TTL}s")


    from csv_stream import CSVStream
    reader = CSVStream(args.csv, skip_existing=not args.once)
    log("Input: chỉ đọc CSV mới append | poll 100 ms khi idle | batch tối đa 128 dòng", flush=True)
    log("REPLAY: đọc từ đầu file một lần; không áp nftables." if args.once else
        "Bỏ qua dữ liệu cũ lúc startup; giữ thứ tự dòng mới và strict thresholds.", flush=True)
    read_error_key, read_error_at = None, 0.0

    try:
        # Dọn rule còn sót; luôn nằm trong try/finally cleanup.
        if firewall_enabled:
            reset_guard()
            create_guard_chain()
        log("READY: đang nhận dòng CSV mới; trạng thái adapt xem ở ADAPT/status.", flush=True)
        while True:
            if adaptive:
                try:
                    adaptive.tick()
                except (OSError, ValueError, KeyError) as exc:
                    adaptive.paused = True
                    log(f"ADAPT PAUSED ERROR: {exc}; giữ cấu hình hiện tại", flush=True)
            now = time.monotonic()

            expired = [ip for ip, rule in active_rules.items() if now >= rule["expiry"]]
            for ip in expired:
                try:
                    remove_source_rule(ip)
                except subprocess.CalledProcessError as exc:
                    log(f"ROLLBACK ERROR src={ip}: {exc}; giữ state và thử lại", flush=True)
                    continue
                log(f"ROLLBACK src={ip} previous_action={active_rules[ip]['action']} (chỉ xóa chain IP này)", flush=True)
                active_rules.pop(ip)
                if report:
                    report.dirty = True

            try:
                started = time.perf_counter()
                invalid_before, resets_before = reader.invalid_rows, reader.resets
                records = reader.poll()
                read_seconds += time.perf_counter() - started
                rows_received += len(records)
                if reader.invalid_rows != invalid_before:
                    log(f"CSV WARNING: bỏ {reader.invalid_rows-invalid_before} dòng malformed", flush=True)
                if reader.resets != resets_before:
                    log("CSV WARNING: file rotated/truncated; đọc generation mới", flush=True)
                df = pd.DataFrame(records)
                if df.empty:
                    flows, x = df, df
                else:
                    if "Dst Port" not in df:
                        raise ValueError("CSV thiếu Dst Port")
                    flows = df[pd.to_numeric(df["Dst Port"], errors="coerce") == TARGET_PORT]
                    flows, x = prepare_batch(flows, features, seen, report)
                if not flows.empty:
                    started = time.perf_counter()
                    scores = predict_scores(model, scaler, x)
                    inference_seconds += time.perf_counter() - started
                    batches += 1
                else:
                    scores = []
                for (_, row), value in zip(flows.iterrows(), scores):
                    source_ip = str(row["Src IP"])
                    score = float(value)
                    adaptive_ready = True
                    policy_version = "offline_v2_10pct"
                    if adaptive:
                        policy_version = adaptive.active['version'] if adaptive.active else "offline_v2_10pct"
                        # Pin policy for this row before learning; a newly approved
                        # version is used from the NEXT row, never to evaluate itself.
                        t_limit, t_block = adaptive.thresholds
                        adaptive_ready = adaptive.can_enforce
                        try:
                            adaptive.observe(row, score, intervened=source_ip in active_rules)
                        except (OSError, ValueError, KeyError, TypeError) as exc:
                            adaptive.paused = True
                            log(f"ADAPT PAUSED ERROR: {exc}; không tự đổi ngưỡng", flush=True)
                    action = decide_action(score, t_limit, t_block)
                    decision_wall_ns = time.time_ns() if measurement else None
                    decision_count += 1
                    if report:
                        report.observe(source_ip, action, score)

                    decision_time = time.perf_counter()

                    flow_log.emit(
                        "DECISION", source_ip, action,
                        f"DECISION "
                        f"src={source_ip} "
                        f"duration={row['Flow Duration']} "
                        f"score={score:.10g} "
                        f"action={action} "
                        f"src_port={row.get('Src Port', '?')} "
                        f"dst={row.get('Dst IP', '?')}:{row.get('Dst Port', '?')}",
                    )

                    # PASS không tạo firewall rule mới.
                    if not firewall_enabled or not adaptive_ready or action == "PASS":
                        continue

                    current = active_rules.get(source_ip)
                    event = measurement.begin(
                        row, action, score, decision_wall_ns, already_active=current is not None,
                        policy={"threshold_version": policy_version, "t_limit": t_limit, "t_block": t_block},
                    ) if measurement else None

                    # Chưa có rule -> áp quyết định mới.
                    if current is None:
                        try:
                            if action == "LIMIT":
                                apply_limit(source_ip)

                            elif action == "BLOCK":
                                apply_block(source_ip)

                            enforcement_wall_ns = time.time_ns() if measurement else None
                            enforcement_time = time.perf_counter()

                            mitigation_ms = (
                                (enforcement_wall_ns - decision_wall_ns) / 1_000_000
                                if measurement else (enforcement_time - decision_time) * 1000
                            )

                            active_rules[source_ip] = {
                                "action": action,
                                "expiry": (
                                    time.monotonic()
                                    + RULE_TTL
                                ),
                            }

                            if measurement:
                                try:
                                    measurement.complete(event, enforcement_wall_ns)
                                except (OSError, ValueError) as exc:
                                    log(f"MEASUREMENT SAVE ERROR: {exc}", flush=True)

                            log(
                                f"ENFORCED "
                                f"src={source_ip} "
                                f"action={action} "
                                f"mitigation_ms={mitigation_ms:.3f}",
                                flush=True
                            )

                        except Exception as e:
                            if measurement:
                                measurement.fail(event, e)
                            # Atomic nft batch failed: no partial rule; other IPs stay intact.
                            log(
                                f"ENFORCEMENT ERROR: {e}",
                                flush=True
                            )

                        continue

                    current_action = current["action"]

                    # LIMIT -> BLOCK: nâng mức ngay.
                    if (
                        current_action == "LIMIT"
                        and action == "BLOCK"
                    ):
                        try:
                            log(
                                f"ESCALATE "
                                f"src={source_ip} "
                                f"LIMIT->BLOCK",
                                flush=True
                            )

                            apply_block(source_ip)

                            enforcement_wall_ns = time.time_ns() if measurement else None
                            enforcement_time = time.perf_counter()

                            mitigation_ms = (
                                (enforcement_wall_ns - decision_wall_ns) / 1_000_000
                                if measurement else (enforcement_time - decision_time) * 1000
                            )

                            active_rules[source_ip] = {
                                "action": "BLOCK",
                                "expiry": (
                                    time.monotonic()
                                    + RULE_TTL
                                ),
                            }

                            log(
                                f"ENFORCED "
                                f"src={source_ip} "
                                f"action=BLOCK "
                                f"mitigation_ms={mitigation_ms:.3f}",
                                flush=True
                            )

                        except Exception as e:
                            # Atomic failure leaves the previous LIMIT rule/state intact.
                            # Do not remove rules belonging to other source IPs.

                            log(
                                f"ESCALATION ERROR: {e}",
                                flush=True
                            )

                        continue

                    # Nếu đang BLOCK thì không tự hạ xuống LIMIT.
                    # Nếu đang LIMIT và lại LIMIT thì giữ nguyên.
                    flow_log.emit(
                        "KEEP", source_ip, (current_action, action),
                        f"KEEP "
                        f"src={source_ip} "
                        f"active={current_action} "
                        f"new={action}",
                    )

            except Exception as e:
                error_key = f"{type(e).__name__}: {e}"
                now = time.monotonic()
                if error_key != read_error_key or now - read_error_at >= 5:
                    log(f"READ/INFERENCE ERROR: {error_key} (thử lại; log lặp tối đa mỗi 5s)", flush=True)
                    read_error_key, read_error_at = error_key, now
                if args.once:
                    raise

            if report:
                report.show(active_rules)
            if args.once and not reader.has_backlog:
                if decision_count == 0:
                    raise RuntimeError("Dry-run không có flow hợp lệ để inference")
                break
            # Drain existing backlog immediately; sleep only if no new bytes remain.
            if not reader.has_backlog:
                time.sleep(POLL_SECONDS)

    except KeyboardInterrupt:
        log("\nStopping controller...")

    finally:
        flow_log.finish()
        log(f"PERFORMANCE: dòng mới={rows_received}, decisions={decision_count}, batches={batches}, "
            f"CSV đọc={reader.bytes_read} bytes/{read_seconds*1000:.1f} ms, "
            f"MLP batches={inference_seconds*1000:.1f} ms. Không phải detection delay.", flush=True)
        if report:
            report.show(active_rules, force=True)
        if firewall_enabled:
            reset_guard()
            log("Firewall cleanup attempted: inet ddos_guard (verify nft list tables).")
            if measurement:
                try:
                    measurement.close(time.time_ns())
                except (OSError, ValueError, KeyError) as exc:
                    log(f"MEASUREMENT FINALIZE ERROR: {exc}", flush=True)
        else:
            log("SHADOW/DRY RUN completed; nftables untouched.")
        if adaptive:
            adaptive.close()

if __name__ == "__main__":
    main()
