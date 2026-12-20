from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = ROOT / "results" / "rf_A_seed42.joblib"
LIVE_PATH = ROOT / "tools" / "CICFlowMeter" / "data" / "daily" / "2026-10-23_Flow.csv"

# Tên feature trong dữ liệu train -> tên CICFlowMeter live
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

    # CIC-DDoS2019 dùng tên CWE, CICFlowMeter hiện tại xuất CWR.
    "CWR Flag Count": "CWE Flag Count",
}

print("Loading model:", MODEL_PATH)
bundle = joblib.load(MODEL_PATH)

features = bundle["features"]

print("Model feature count:", len(features))

df = pd.read_csv(LIVE_PATH)
df.columns = df.columns.str.strip()

print("Live rows:", len(df))
print("Live columns:", len(df.columns))

df = df.rename(columns=RENAME)

missing = [f for f in features if f not in df.columns]

print("\nMissing model features:", len(missing))

for feature in missing:
    print(" -", feature)

if not missing:
    print("\nOK: all 65 model features are available.")

    print("\nFeature order:")
    for i, feature in enumerate(features, 1):
        print(f"{i:02d}. {feature}")
else:
    raise SystemExit("\nSTOP: do not run inference yet.")
