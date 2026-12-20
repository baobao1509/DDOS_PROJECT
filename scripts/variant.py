import pathlib

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
SEEDS = [42, 43, 44]
BLOCK_FBR, LIMIT_FBR = 0.01, 0.05  # dat truoc, khong chinh sau khi xem test
META = {"Timestamp", "label_raw", "src_file", "family", "y"}
DROP = ["Source Port", "Destination Port", "Inbound"]
RF = dict(n_estimators=100, n_jobs=-1, class_weight="balanced_subsample")

tr = pd.read_parquet(ROOT / "data/processed/train.parquet")
te = pd.read_parquet(ROOT / "data/processed/test.parquet")
const = [c for c in tr.columns if c not in META and tr[c].nunique() == 1]
feats = [c for c in tr.columns if c not in META and c not in const + DROP]
ytr, yte = tr["y"].to_numpy(), te["y"].to_numpy()
ben, att = yte == 0, yte == 1


def thr_for_fbr(p, y, target):
    # co khong qua `target` ti le benign co p > nguong
    return float(np.quantile(p[y == 0], 1 - target))


rows, fam_rows = [], []
for seed in SEEDS:
    # xac suat out-of-fold tren train, chia nhom theo file
    oof = np.zeros(len(tr))
    for a, b in GroupKFold(n_splits=5).split(tr, ytr, groups=tr["src_file"]):
        m = RandomForestClassifier(random_state=seed, **RF)
        m.fit(tr.iloc[a][feats], ytr[a])
        oof[b] = m.predict_proba(tr.iloc[b][feats])[:, 1]
    t_block = thr_for_fbr(oof, ytr, BLOCK_FBR)
    t_limit = min(thr_for_fbr(oof, ytr, LIMIT_FBR), t_block)

    final = RandomForestClassifier(random_state=seed, **RF).fit(tr[feats], ytr)
    p = final.predict_proba(te[feats])[:, 1]
    block = p > t_block
    limit = (p > t_limit) & ~block
    base = p >= 0.5  # baseline: chan cung o 0.5

    rows.append({
        "seed": seed, "t_block": t_block, "t_limit": t_limit,
        "base_fbr": base[ben].mean(), "base_recall": base[att].mean(),
        "var_fbr_block": block[ben].mean(),
        "var_benign_throttled": limit[ben].mean(),
        "var_atk_blocked": block[att].mean(),
        "var_atk_limited": limit[att].mean(),
        "var_atk_passed": (~(block | limit))[att].mean(),
    })
    f = (te.assign(blocked=block, mitigated=block | limit)
         .groupby("family")[["blocked", "mitigated"]].mean().reset_index())
    f["seed"] = seed
    fam_rows.append(f)

res = pd.DataFrame(rows)
res.to_csv(RES / "variant_results.csv", index=False)
fam = pd.concat(fam_rows)
fam.to_csv(RES / "variant_per_family.csv", index=False)

pd.set_option("display.width", 200, "display.max_columns", 30)
print("=== TRUNG BINH / STD (3 seed) ===")
print(res.drop(columns="seed").agg(["mean", "std"]).round(4).T.to_string())
print("\n=== THEO HO (trung binh 3 seed): blocked / mitigated ===")
print(fam.groupby("family")[["blocked", "mitigated"]].mean().round(4).to_string())