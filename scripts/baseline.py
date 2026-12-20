import json
import pathlib
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, f1_score,
                             precision_score, recall_score, roc_auc_score)

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RES.mkdir(exist_ok=True)

SEEDS = [42, 43, 44]  # khop configs/success_criteria.yaml
META = {"Timestamp", "label_raw", "src_file", "family", "y"}
PORTS = ["Source Port", "Destination Port"]
DIRECTION = ["Inbound"]
RF_PARAMS = dict(n_estimators=100, n_jobs=-1, class_weight="balanced_subsample")
RULE_FEATURE, RULE_FPR = "Flow Packets/s", 0.01

tr = pd.read_parquet(ROOT / "data/processed/train.parquet")
te = pd.read_parquet(ROOT / "data/processed/test.parquet")
ytr, yte = tr["y"].to_numpy(), te["y"].to_numpy()

all_feat = [c for c in tr.columns if c not in META]
const = [c for c in all_feat if tr[c].nunique() == 1]
base = [c for c in all_feat if c not in const + PORTS + DIRECTION]
FEATURE_SETS = {
    "A_behavior": base,
    "B_plus_ports": base + PORTS,
    "C_plus_ports_inbound": base + PORTS + DIRECTION,
}


def metrics(y, pred, score):
    return {
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "pr_auc": average_precision_score(y, score),
        "roc_auc": roc_auc_score(y, score),
        "false_block_rate": float(pred[y == 0].mean()),  # benign bi chan nham
    }


def flagged_by_family(pred):
    # BENIGN: ti le bi chan nham. Ho tan cong: recall.
    return te.assign(pred=pred).groupby("family")["pred"].mean().to_dict()


rows, fam_rows = [], []

# ---- Baseline 1: luat nguong (khong co yeu to ngau nhien) ----
s_tr = tr[RULE_FEATURE].to_numpy(dtype=float)
sign = 1.0 if roc_auc_score(ytr, s_tr) >= 0.5 else -1.0
thr = np.quantile((sign * s_tr)[ytr == 0], 1 - RULE_FPR)
s_te = sign * te[RULE_FEATURE].to_numpy(dtype=float)
t0 = time.perf_counter()
pred = (s_te > thr).astype(int)
dt = time.perf_counter() - t0
row = {"model": f"Rule({RULE_FEATURE})", "feature_set": "-", "n_features": 1,
       "seed": "-", "fit_s": 0.0, "predict_s": dt,
       "us_per_flow": dt / len(te) * 1e6}
row.update(metrics(yte, pred, s_te))
rows.append(row)
for fam, v in flagged_by_family(pred).items():
    fam_rows.append({"model": row["model"], "feature_set": "-", "seed": "-",
                     "family": fam, "flagged_rate": v})

# ---- Baseline 2: Random Forest, 3 bo feature x 3 seed ----
for name, feats in FEATURE_SETS.items():
    for seed in SEEDS:
        clf = RandomForestClassifier(random_state=seed, **RF_PARAMS)
        t0 = time.perf_counter()
        clf.fit(tr[feats], ytr)
        fit_s = time.perf_counter() - t0
        t0 = time.perf_counter()
        proba = clf.predict_proba(te[feats])[:, 1]
        pred_s = time.perf_counter() - t0
        pred = (proba >= 0.5).astype(int)

        row = {"model": "RandomForest", "feature_set": name,
               "n_features": len(feats), "seed": seed, "fit_s": fit_s,
               "predict_s": pred_s, "us_per_flow": pred_s / len(te) * 1e6}
        row.update(metrics(yte, pred, proba))
        rows.append(row)
        for fam, v in flagged_by_family(pred).items():
            fam_rows.append({"model": "RandomForest", "feature_set": name,
                             "seed": seed, "family": fam, "flagged_rate": v})
        if name == "A_behavior" and seed == SEEDS[0]:
            (pd.Series(clf.feature_importances_, index=feats)
            .sort_values(ascending=False)
            .to_csv(RES / "rf_importance_A_seed42.csv", header=["importance"]))

            import joblib
            joblib.dump(
                {"model": clf, "features": feats},
                RES / "rf_A_seed42.joblib"
            )
            print("Đã lưu mô hình:", RES / "rf_A_seed42.joblib")
        print(f"[{name} seed={seed}] f1={row['f1']:.4f} "
              f"recall={row['recall']:.4f} fbr={row['false_block_rate']:.4f} "
              f"fit={fit_s:.0f}s")

res = pd.DataFrame(rows)
fam = pd.DataFrame(fam_rows)
res.to_csv(RES / "baseline_results.csv", index=False)
fam.to_csv(RES / "baseline_per_family.csv", index=False)
(RES / "baseline_config.json").write_text(json.dumps({
    "seeds": SEEDS, "rf_params": RF_PARAMS,
    "rule": {"feature": RULE_FEATURE, "target_fpr_on_train": RULE_FPR,
             "sign": sign, "threshold": float(thr)},
    "constant_columns_dropped": const,
    "feature_sets": FEATURE_SETS}, indent=2, ensure_ascii=False))

pd.set_option("display.width", 200, "display.max_columns", 30)
cols = ["precision", "recall", "f1", "pr_auc", "false_block_rate",
        "fit_s", "us_per_flow"]
print("\n=== TRUNG BINH (std) THEO MO HINH x BO FEATURE ===")
g = res.groupby(["model", "feature_set"])[cols]
print(g.mean().round(4).to_string())
print(g.std().round(4).to_string())

print("\n=== TY LE BI CHAN THEO HO (RF, bo A, trung binh 3 seed) ===")
sub = fam[(fam.model == "RandomForest") & (fam.feature_set == "A_behavior")]
print(sub.groupby("family")["flagged_rate"].mean().round(4).to_string())
print("\nDa luu ket qua vao", RES)