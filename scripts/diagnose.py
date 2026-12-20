import pathlib

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = pathlib.Path(__file__).resolve().parent.parent
META = {"Timestamp", "label_raw", "src_file", "family", "y"}
DROP = ["Source Port", "Destination Port", "Inbound"]
RF = dict(n_estimators=100, n_jobs=-1, class_weight="balanced_subsample",
          random_state=42)

tr = pd.read_parquet(ROOT / "data/processed/train.parquet")
te = pd.read_parquet(ROOT / "data/processed/test.parquet")
const = [c for c in tr.columns if c not in META and tr[c].nunique() == 1]
feats = [c for c in tr.columns if c not in META and c not in const + DROP]
ytr, yte = tr["y"].to_numpy(), te["y"].to_numpy()

print("=== 1. Luat nguong: Flow Packets/s so voi 2e6 ===")
for n, d in (("train", tr), ("test", te)):
    s = d["Flow Packets/s"]
    print(n,
          "| benign>=2e6:", round(float((s[d["y"] == 0] >= 2e6).mean()), 4),
          "| attack>=2e6:", round(float((s[d["y"] == 1] >= 2e6).mean()), 4),
          "| attack>2e6:", round(float((s[d["y"] == 1] > 2e6).mean()), 4))

print("\n=== 2. Xac suat tan cong cua BENIGN: train(OOF) vs test ===")
oof = np.zeros(len(tr))
for a, b in GroupKFold(n_splits=5).split(tr, ytr, groups=tr["src_file"]):
    m = RandomForestClassifier(**RF).fit(tr.iloc[a][feats], ytr[a])
    oof[b] = m.predict_proba(tr.iloc[b][feats])[:, 1]
full = RandomForestClassifier(**RF).fit(tr[feats], ytr)
p_te = full.predict_proba(te[feats])[:, 1]
q = [0.5, 0.9, 0.95, 0.99]
print(pd.DataFrame({"train_OOF_benign": np.quantile(oof[ytr == 0], q),
                    "test_benign": np.quantile(p_te[yte == 0], q)},
                   index=[f"phan vi {x}" for x in q]).round(4).to_string())

print("\n=== 3. Feature khac nhau nhat giua BENIGN train va BENIGN test ===")
btr = tr[tr["y"] == 0]
bte = te[te["y"] == 0]
lab = np.r_[np.zeros(len(btr)), np.ones(len(bte))]
rows = []
for c in feats:
    auc = roc_auc_score(lab, np.r_[btr[c].to_numpy(), bte[c].to_numpy()])
    rows.append((c, round(max(auc, 1 - auc), 4)))
print(pd.DataFrame(rows, columns=["feature", "strength"])
      .sort_values("strength", ascending=False).head(10).to_string(index=False))

print("\n=== 4. BENIGN trong ngay test theo gio ===")
ts = pd.to_datetime(bte["Timestamp"], errors="coerce")
print("Timestamp khong doc duoc:", int(ts.isna().sum()), "/", len(ts))
print(ts.dt.hour.value_counts().sort_index().to_string())