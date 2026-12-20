import pathlib
import pandas as pd
from sklearn.metrics import roc_auc_score

# Deductio viae absolutae ex directorio radice projecti (~/ddos-project)
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
TRAIN_PATH = BASE_DIR / "data" / "processed" / "train.parquet"
RESULTS_DIR = BASE_DIR / "results"

if not TRAIN_PATH.exists():
    raise FileNotFoundError(
        f"Phaenomenon non inventum: {TRAIN_PATH}. "
        "Prius curre 'python3 build_dataset.py' ut data parentur!"
    )

tr = pd.read_parquet(TRAIN_PATH)

META = {"Timestamp", "label_raw", "src_file", "family", "y"}
feat = [c for c in tr.columns if c not in META]

const = [c for c in feat if tr[c].nunique() == 1]
feat = [c for c in feat if c not in const]
print(f"Bo {len(const)} cot hang so, con {len(feat)} feature\n")

# AUC uniuscuiusque notae computationalis
rows = []
for c in feat:
    auc = roc_auc_score(tr["y"], tr[c])
    rows.append((c, round(auc, 4), round(max(auc, 1 - auc), 4)))

res = pd.DataFrame(rows, columns=["feature", "auc", "strength"])
res = res.sort_values("strength", ascending=False)

# Directoria spatiumque pro eventibus praeparanda
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
res.to_csv(RESULTS_DIR / "eda_feature_auc.csv", index=False)

print("=== 20 feature manh nhat (strength = max(auc, 1-auc)) ===")
print(res.head(20).to_string(index=False))

# Columnae suspectae: valores communes per classem
for c in ["Protocol", "Inbound", "Destination Port", "Source Port"]:
    if c not in tr.columns:
        continue
    print(f"\n--- {c}: top 5 gia tri (ti le) ---")
    for y, name in ((0, "BENIGN"), (1, "ATTACK")):
        vc = tr.loc[tr["y"] == y, c].value_counts(normalize=True).head(5)
        print(f"  {name:7}", {int(k): round(float(v), 3) for k, v in vc.items()})