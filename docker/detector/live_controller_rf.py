import time
import ipaddress
import subprocess
import joblib
import numpy as np
import pandas as pd

CSV_PATH = "/host_tmp/cic_live_current_flows.csv"
MODEL_PATH = "/models/rf_A_seed42.joblib"

TARGET_PORT = 9090
LAB_NETWORK = ipaddress.ip_network("172.24.0.0/16")

T_LIMIT = 0.27
T_BLOCK = 0.5838

POLL_SECONDS = 1.0
RULE_TTL = 10.0

TABLE = "ddos_guard"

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


def decide_action(score):
    if score > T_BLOCK:
        return "BLOCK"
    elif score > T_LIMIT:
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
    reset_guard()

    run_nft(
        "add", "table", "inet", TABLE
    )

    run_nft(
        "add", "chain", "inet", TABLE, "input",
        "{",
        "type", "filter",
        "hook", "input",
        "priority", "0", ";",
        "policy", "accept", ";",
        "}",
    )


def apply_limit(source_ip):
    create_guard_chain()

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "tcp", "dport", str(TARGET_PORT),
        "ct", "state", "new",
        "limit", "rate", "5/second",
        "burst", "5", "packets",
        "accept",
    )

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "tcp", "dport", str(TARGET_PORT),
        "ct", "state", "new",
        "drop",
    )


def apply_block(source_ip):
    create_guard_chain()

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "tcp", "dport", str(TARGET_PORT),
        "drop",
    )


bundle = joblib.load(MODEL_PATH)
model = bundle["model"]
features = bundle["features"]

# Dọn rule còn sót từ lần chạy trước.
reset_guard()

seen = set()

# Mỗi IP lưu:
# {
#     "action": "LIMIT" hoặc "BLOCK",
#     "expiry": thời điểm hết TTL
# }
active_rules = {}

print("LIVE CONTROLLER STARTED")
print("MODE: LIVE")
print(f"Target port: {TARGET_PORT}")
print(f"Allowed lab network: {LAB_NETWORK}")
print(f"Rule TTL: {RULE_TTL}s")


# Bỏ qua snapshot đã tồn tại trước khi controller start.
try:
    initial = pd.read_csv(CSV_PATH)

    initial = initial[
        pd.to_numeric(
            initial["Dst Port"],
            errors="coerce"
        ) == TARGET_PORT
    ]

    for _, row in initial.iterrows():
        seen.add((
            str(row["Flow ID"]),
            str(row["Flow Duration"]),
        ))

    print(f"Ignoring {len(seen)} existing snapshots.")

except Exception as e:
    print("Initial read error:", e)


try:
    while True:

        now = time.monotonic()

        # Prototype hiện chỉ có một ddos_guard table.
        expired = [
            ip
            for ip, rule in active_rules.items()
            if now >= rule["expiry"]
        ]

        if expired:
            reset_guard()

            for ip in expired:
                old_action = active_rules[ip]["action"]

                print(
                    f"ROLLBACK "
                    f"src={ip} "
                    f"previous_action={old_action}",
                    flush=True
                )

                active_rules.pop(ip, None)

        try:
            df = pd.read_csv(CSV_PATH)

            flows = df[
                pd.to_numeric(
                    df["Dst Port"],
                    errors="coerce"
                ) == TARGET_PORT
            ].copy()

            for _, row in flows.iterrows():

                key = (
                    str(row["Flow ID"]),
                    str(row["Flow Duration"]),
                )

                if key in seen:
                    continue

                seen.add(key)

                source_ip = str(row["Src IP"])

                # Chỉ cho phép tác động IP trong mạng lab.
                if not safe_source_ip(source_ip):
                    print(
                        f"SKIP unsafe source IP: {source_ip}",
                        flush=True
                    )
                    continue

                values = {}
                missing = False

                for feature in features:
                    live_name = COLUMN_MAP.get(
                        feature,
                        feature
                    )

                    if live_name not in flows.columns:
                        print(
                            f"SKIP missing feature: "
                            f"{feature} -> {live_name}",
                            flush=True
                        )
                        missing = True
                        break

                    values[feature] = pd.to_numeric(
                        row[live_name],
                        errors="coerce"
                    )

                if missing:
                    continue

                X = pd.DataFrame(
                    [values],
                    columns=features
                )

                if not np.isfinite(
                    X.to_numpy()
                ).all():
                    print(
                        "SKIP NaN/Inf",
                        flush=True
                    )
                    continue

                score = model.predict_proba(X)[0, 1]
                action = decide_action(score)

                decision_time = time.time()

                print(
                    f"DECISION "
                    f"src={source_ip} "
                    f"duration={row['Flow Duration']} "
                    f"score={score:.4f} "
                    f"action={action}",
                    flush=True
                )

                # PASS không tạo firewall rule mới.
                if action == "PASS":
                    continue

                current = active_rules.get(source_ip)

                # Chưa có rule -> áp quyết định mới.
                if current is None:
                    try:
                        if action == "LIMIT":
                            apply_limit(source_ip)

                        elif action == "BLOCK":
                            apply_block(source_ip)

                        enforcement_time = time.time()

                        mitigation_ms = (
                            enforcement_time - decision_time
                        ) * 1000

                        active_rules[source_ip] = {
                            "action": action,
                            "expiry": (
                                time.monotonic()
                                + RULE_TTL
                            ),
                        }

                        print(
                            f"ENFORCED "
                            f"src={source_ip} "
                            f"action={action} "
                            f"mitigation_ms={mitigation_ms:.3f}",
                            flush=True
                        )

                    except Exception as e:
                        reset_guard()
                        active_rules.pop(source_ip, None)

                        print(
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
                        print(
                            f"ESCALATE "
                            f"src={source_ip} "
                            f"LIMIT->BLOCK",
                            flush=True
                        )

                        apply_block(source_ip)

                        enforcement_time = time.time()

                        mitigation_ms = (
                            enforcement_time - decision_time
                        ) * 1000

                        active_rules[source_ip] = {
                            "action": "BLOCK",
                            "expiry": (
                                time.monotonic()
                                + RULE_TTL
                            ),
                        }

                        print(
                            f"ENFORCED "
                            f"src={source_ip} "
                            f"action=BLOCK "
                            f"mitigation_ms={mitigation_ms:.3f}",
                            flush=True
                        )

                    except Exception as e:
                        # Fail-safe: nếu escalation lỗi,
                        # dọn rule project thay vì để trạng thái
                        # firewall không rõ ràng.
                        reset_guard()
                        active_rules.pop(source_ip, None)

                        print(
                            f"ESCALATION ERROR: {e}",
                            flush=True
                        )

                    continue

                # Nếu đang BLOCK thì không tự hạ xuống LIMIT.
                # Nếu đang LIMIT và lại LIMIT thì giữ nguyên.
                print(
                    f"KEEP "
                    f"src={source_ip} "
                    f"active={current_action} "
                    f"new={action}",
                    flush=True
                )

        except Exception as e:
            print(
                f"READ ERROR: {e}",
                flush=True
            )

        time.sleep(POLL_SECONDS)

except KeyboardInterrupt:
    print("\nStopping controller...")

finally:
    reset_guard()
    print("Firewall rollback completed.")