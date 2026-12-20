import joblib
import numpy as np
import pandas as pd

CSV_PATH = "/host_tmp/cic_live_current_flows.csv"
MODEL_PATH = "/models/rf_A_seed42.joblib"

# Chỉ xét traffic đi vào dịch vụ thử nghiệm của detector.
TARGET_PORT = 9090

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

    # CIC-DDoS2019/model dùng tên CWE,
    # CICFlowMeter live xuất CWR.
    "CWE Flag Count": "CWR Flag Count",
}


bundle = joblib.load(MODEL_PATH)
model = bundle["model"]
features = bundle["features"]

df = pd.read_csv(CSV_PATH)

# Chỉ lấy flow đến port 9090.
flows = df[
    pd.to_numeric(df["Dst Port"], errors="coerce") == TARGET_PORT
].copy()

print("TOTAL CSV ROWS:", len(df))
print("PORT 9090 ROWS:", len(flows))

if flows.empty:
    raise SystemExit("No port 9090 flow available.")

# Tạo DataFrame đúng tên 65 features model yêu cầu.
X = pd.DataFrame(index=flows.index)

missing = []

for feature in features:
    live_name = COLUMN_MAP.get(feature, feature)

    if live_name not in flows.columns:
        missing.append((feature, live_name))
        continue

    X[feature] = pd.to_numeric(
        flows[live_name],
        errors="coerce"
    )

if missing:
    print("\nMISSING FEATURES:")
    for model_name, live_name in missing:
        print(f"  model={model_name!r} live={live_name!r}")

    raise SystemExit(
        "REFUSE TO PREDICT: required features are missing."
    )

# Không tự ý thay NaN/Inf bằng 0.
bad = ~np.isfinite(X.to_numpy()).all(axis=1)

if bad.any():
    print("INVALID ROWS:", int(bad.sum()))
    X = X.loc[~bad]
    flows = flows.loc[X.index]

if X.empty:
    raise SystemExit(
        "REFUSE TO PREDICT: no valid flow remains."
    )

scores = model.predict_proba(X[features])[:, 1]

result = flows[
    ["Flow ID", "Src IP", "Dst IP", "Dst Port", "Flow Duration"]
].copy()

result["score"] = scores

def action(score):
    if score > 0.5838:
        return "BLOCK"
    if score > 0.27:
        return "LIMIT"
    return "PASS"

result["action"] = result["score"].apply(action)

print("\nLAST 10 VALID PORT-9090 SNAPSHOTS:")
print(
    result.tail(10).to_string(
        index=False,
        columns=[
            "Flow ID",
            "Src IP",
            "Flow Duration",
            "score",
            "action",
        ],
    )
)
