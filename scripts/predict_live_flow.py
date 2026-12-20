from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = ROOT / "results" / "rf_A_seed42.joblib"

# Nếu truyền đường dẫn ở command line thì dùng đường dẫn đó.
# Nếu không thì mặc định dùng file snapshot live.
LIVE_PATH = Path(
    sys.argv[1]
    if len(sys.argv) > 1
    else "/tmp/cic_live_current_flows.csv"
)

T_LIMIT = 0.27
T_BLOCK = 0.5838

RENAME = {
    "Total Fwd Packet": "Total Fwd Packets",
    "Total Bwd packets": "Total Backward Packets",
    "Total Length of Fwd Packet": "Total Length of Fwd Packets",
    "Total Length of Bwd Packet": "Total Length of Bwd Packets",
    "Packet Length Min": "Min Packet Length",
    "Packet Length Max": "Max Packet Length",
    "Fwd Segment Size Avg": "Avg Fwd Segment Size",
    "Bwd Segment Size Avg": "Avg Bwd Segment Size",
    "FWD Init Win Bytes": "Init_Win_bytes_forward",
    "Bwd Init Win Bytes": "Init_Win_bytes_backward",
    "Fwd Act Data Pkts": "act_data_pkt_fwd",
    "Fwd Seg Size Min": "min_seg_size_forward",
    "CWR Flag Count": "CWE Flag Count",
}

# --------------------------------------------------
# 1. Load Random Forest
# --------------------------------------------------

bundle = joblib.load(MODEL_PATH)
model = bundle["model"]
features = bundle["features"]

# --------------------------------------------------
# 2. Load CICFlowMeter snapshots
# --------------------------------------------------

df = pd.read_csv(LIVE_PATH)

df.columns = df.columns.str.strip()
df = df.rename(columns=RENAME)

missing = [f for f in features if f not in df.columns]

if missing:
    raise RuntimeError(
        f"Missing features: {missing}"
    )

# --------------------------------------------------
# 3. Lấy flow TCP tới port 9090
# --------------------------------------------------

target = df[
    pd.to_numeric(
        df["Dst Port"],
        errors="coerce"
    ) == 9090
].copy()

if target.empty:
    raise RuntimeError(
        "Không tìm thấy flow có Dst Port = 9090"
    )

# Nếu file có nhiều lần test 9090,
# lấy Flow ID xuất hiện cuối cùng.
flow_id = target["Flow ID"].iloc[-1]

target = target[
    target["Flow ID"] == flow_id
].copy()

# Sắp theo tuổi flow.
target["Flow Duration"] = pd.to_numeric(
    target["Flow Duration"],
    errors="coerce"
)

target = target.sort_values(
    "Flow Duration"
).reset_index(drop=True)

# --------------------------------------------------
# 4. Chuẩn bị 65 features
# --------------------------------------------------

X = target[features].apply(
    pd.to_numeric,
    errors="coerce"
)

values = X.to_numpy(dtype=float)

bad = ~np.isfinite(values)

if bad.any():
    bad_positions = np.argwhere(bad)

    bad_features = sorted({
        features[col]
        for _, col in bad_positions
    })

    raise RuntimeError(
        f"NaN/Inf in live features: {bad_features}"
    )

# --------------------------------------------------
# 5. Random Forest -> điểm nghi ngờ
# --------------------------------------------------

scores = model.predict_proba(X)[:, 1]

target["score"] = scores

# CICFlowMeter Flow Duration ở đây là microseconds.
target["flow_age_s"] = (
    target["Flow Duration"] / 1_000_000
)

# --------------------------------------------------
# 6. v2 decision
# --------------------------------------------------

def decide(score):
    if score > T_BLOCK:
        return "BLOCK"
    elif score > T_LIMIT:
        return "LIMIT"
    else:
        return "PASS"


target["action"] = [
    decide(float(score))
    for score in scores
]

# --------------------------------------------------
# 7. In timeline
# --------------------------------------------------

print("=== LIVE FLOW TIMELINE ===")
print("File          :", LIVE_PATH)
print("Flow ID       :", flow_id)
print("Src IP        :", target["Src IP"].iloc[0])
print("Dst IP        :", target["Dst IP"].iloc[0])
print("Dst Port      :", target["Dst Port"].iloc[0])

print("\n=== v2 FIXED THRESHOLDS ===")
print(f"t_limit       : {T_LIMIT}")
print(f"t_block       : {T_BLOCK}")

print("\n=== RANDOM FOREST TIMELINE ===")

print(
    f"{'Age (s)':>10} "
    f"{'Score':>10} "
    f"{'Action':>10} "
    f"{'Fwd':>8} "
    f"{'Bwd':>8}"
)

print("-" * 52)

for _, row in target.iterrows():
    print(
        f"{row['flow_age_s']:10.3f} "
        f"{row['score']:10.6f} "
        f"{row['action']:>10} "
        f"{int(row['Total Fwd Packets']):8d} "
        f"{int(row['Total Backward Packets']):8d}"
    )

print(
    "\nNOTE: partial-flow observation only; "
    "no enforcement performed."
)