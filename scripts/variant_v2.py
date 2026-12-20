# import json
# import pathlib

# import numpy as np
# import pandas as pd
# from sklearn.ensemble import RandomForestClassifier

# ROOT = pathlib.Path(__file__).resolve().parent.parent
# RES = ROOT / "results"
# SEEDS = [42, 43, 44]
# FRACS = [0.02, 0.05, 0.10]      # dat truoc; ket qua chinh = 0.10
# PRIMARY = 0.10
# BLOCK_FBR, LIMIT_FBR = 0.01, 0.05
# META = {"Timestamp", "label_raw", "src_file", "family", "y"}
# DROP = ["Source Port", "Destination Port", "Inbound"]
# RF = dict(n_estimators=100, n_jobs=-1, class_weight="balanced_subsample")

# tr = pd.read_parquet(ROOT / "data/processed/train.parquet")
# te = pd.read_parquet(ROOT / "data/processed/test.parquet")
# ts = pd.to_datetime(te["Timestamp"]).to_numpy()
# const = [c for c in tr.columns if c not in META and tr[c].nunique() == 1]
# feats = [c for c in tr.columns if c not in META and c not in const + DROP]
# ytr, yte = tr["y"].to_numpy(), te["y"].to_numpy()

# # ---------- Phan 1: luat don tot nhat (chon tren train, FPR train <= 1%) ----------
# best = None
# for c in feats:
#     for sign in (1.0, -1.0):
#         s = sign * tr[c].to_numpy(dtype=float)
#         t = float(np.quantile(s[ytr == 0], 1 - BLOCK_FBR))
#         rec = float((s[ytr == 1] > t).mean())  # '>' nghiem ngat: FPR train <= 1%
#         if best is None or rec > best[0]:
#             best = (rec, c, sign, t)
# rec_tr, rc, rsign, rt = best
# flag = rsign * te[rc].to_numpy(dtype=float) > rt
# rule = {"feature": rc, "sign": rsign, "threshold": rt,
#         "train_recall": rec_tr,
#         "test_fbr": float(flag[yte == 0].mean()),
#         "test_recall": float(flag[yte == 1].mean())}
# (RES / "rule_best.json").write_text(json.dumps(rule, indent=2))
# print("=== LUAT DON TOT NHAT (chon tren train) ===")
# print(json.dumps(rule, indent=2))

# # ---------- Phan 2: bien the v2 ----------
# pos = np.flatnonzero(yte == 0)
# order = pos[np.argsort(ts[pos], kind="stable")]  # benign theo thoi gian

# rows, fam_rows = [], []
# for seed in SEEDS:
#     m = RandomForestClassifier(random_state=seed, **RF).fit(tr[feats], ytr)
#     p = m.predict_proba(te[feats])[:, 1]
#     for frac in FRACS:
#         n_cal = int(len(order) * frac)
#         cal = np.zeros(len(te), dtype=bool)
#         cal[order[:n_cal]] = True          # benign dung de hieu chinh
#         ev = ~cal                          # danh gia tren phan con lai
#         t_block = float(np.quantile(p[cal], 1 - BLOCK_FBR))
#         t_limit = min(float(np.quantile(p[cal], 1 - LIMIT_FBR)), t_block)
#         block = p > t_block
#         limit = (p > t_limit) & ~block
#         base = p >= 0.5
#         b, a = ev & (yte == 0), ev & (yte == 1)
#         rows.append({
#             "seed": seed, "frac": frac, "n_cal": n_cal,
#             "t_block": t_block, "t_limit": t_limit,
#             "base_fbr": base[b].mean(), "base_recall": base[a].mean(),
#             "var_fbr_block": block[b].mean(),
#             "var_benign_throttled": limit[b].mean(),
#             "var_atk_blocked": block[a].mean(),
#             "var_atk_limited": limit[a].mean(),
#             "var_atk_passed": (~(block | limit))[a].mean(),
#         })
#         if frac == PRIMARY and seed == SEEDS[0]:
#             print("\nHieu chinh bang benign truoc luc:",
#                   pd.Timestamp(ts[order[n_cal - 1]]))
#         if frac == PRIMARY:
#             d = pd.DataFrame({"family": te.loc[ev, "family"].to_numpy(),
#                               "base": base[ev], "blocked": block[ev],
#                               "mitigated": (block | limit)[ev]})
#             fam_rows.append(d.groupby("family").mean().reset_index()
#                             .assign(seed=seed))

# res = pd.DataFrame(rows)
# res.to_csv(RES / "variant_v2_results.csv", index=False)
# pd.concat(fam_rows).to_csv(RES / "variant_v2_per_family.csv", index=False)

# pd.set_option("display.width", 200, "display.max_columns", 30)
# cols = ["t_block", "t_limit", "base_fbr", "base_recall", "var_fbr_block",
#         "var_benign_throttled", "var_atk_blocked", "var_atk_limited",
#         "var_atk_passed"]
# g = res.groupby("frac")[cols]
# print("\n=== TRUNG BINH 3 seed (cot = ti le hieu chinh) ===")
# print(g.mean().round(4).T.to_string())
# print("\n=== STD 3 seed ===")
# print(g.std().round(4).T.to_string())
# print("\n=== THEO HO (ti le hieu chinh 10%, TB 3 seed) ===")
# print(pd.concat(fam_rows).groupby("family")[["base", "blocked", "mitigated"]]
#       .mean().round(4).to_string())






import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
SEEDS = [42, 43, 44]

FRACS = [0.02, 0.05, 0.10]
PRIMARY = 0.10

BLOCK_FBR = 0.01
LIMIT_FBR = 0.05

META = {"Timestamp", "label_raw", "src_file", "family", "y"}
DROP = ["Source Port", "Destination Port", "Inbound"]

RF = dict(
    n_estimators=100,
    n_jobs=-1,
    class_weight="balanced_subsample"
)

# ============================================================
# LOAD DATA
# ============================================================

tr = pd.read_parquet(ROOT / "data/processed/train.parquet")
te = pd.read_parquet(ROOT / "data/processed/test.parquet")

ts = pd.to_datetime(te["Timestamp"]).to_numpy()

const = [
    c for c in tr.columns
    if c not in META and tr[c].nunique() == 1
]

feats = [
    c for c in tr.columns
    if c not in META
    and c not in const + DROP
]

ytr = tr["y"].to_numpy()
yte = te["y"].to_numpy()


# ============================================================
# PHAN 1: LUAT DON TOT NHAT
# ============================================================

best = None

for c in feats:
    for sign in (1.0, -1.0):

        s = sign * tr[c].to_numpy(dtype=float)

        t = float(
            np.quantile(
                s[ytr == 0],
                1 - BLOCK_FBR
            )
        )

        # '>' nghiem ngat -> FPR train <= 1%
        rec = float(
            (s[ytr == 1] > t).mean()
        )

        if best is None or rec > best[0]:
            best = (rec, c, sign, t)


rec_tr, rc, rsign, rt = best

flag = (
    rsign * te[rc].to_numpy(dtype=float)
    > rt
)

rule = {
    "feature": rc,
    "sign": rsign,
    "threshold": rt,
    "train_recall": rec_tr,
    "test_fbr": float(flag[yte == 0].mean()),
    "test_recall": float(flag[yte == 1].mean())
}

(RES / "rule_best.json").write_text(
    json.dumps(rule, indent=2)
)

print("\n========== LUAT DON TOT NHAT ==========")

print(f"Feature          : {rule['feature']}")
print(f"Threshold        : {rule['threshold']:.4f}")
print(f"Recall train     : {rule['train_recall'] * 100:.2f}%")
print(f"Recall test      : {rule['test_recall'] * 100:.2f}%")
print(f"Benign bi chan   : {rule['test_fbr'] * 100:.2f}%")


# ============================================================
# PHAN 2: VARIANT V2
# ============================================================

# Lay benign trong test va sap xep theo thoi gian
pos = np.flatnonzero(yte == 0)

order = pos[
    np.argsort(
        ts[pos],
        kind="stable"
    )
]


rows = []
fam_rows = []


for seed in SEEDS:

    # Train Random Forest
    m = RandomForestClassifier(
        random_state=seed,
        **RF
    ).fit(
        tr[feats],
        ytr
    )

    # Xac suat flow la attack
    p = m.predict_proba(
        te[feats]
    )[:, 1]


    for frac in FRACS:

        # ----------------------------------------------------
        # Lay mot phan benign dau tien de calibration
        # ----------------------------------------------------

        n_cal = int(
            len(order) * frac
        )

        cal = np.zeros(
            len(te),
            dtype=bool
        )

        cal[
            order[:n_cal]
        ] = True

        # Phan con lai dung de danh gia
        ev = ~cal


        # ----------------------------------------------------
        # Tim threshold BLOCK / LIMIT
        # ----------------------------------------------------

        t_block = float(
            np.quantile(
                p[cal],
                1 - BLOCK_FBR
            )
        )

        t_limit = min(
            float(
                np.quantile(
                    p[cal],
                    1 - LIMIT_FBR
                )
            ),
            t_block
        )


        # ----------------------------------------------------
        # BLOCK / LIMIT / PASS
        # ----------------------------------------------------

        block = p > t_block

        limit = (
            (p > t_limit)
            & ~block
        )

        passed = ~(block | limit)


        # Baseline cu: threshold = 0.5
        base = p >= 0.5


        # Benign / Attack trong tap evaluation
        b = ev & (yte == 0)
        a = ev & (yte == 1)


        # ----------------------------------------------------
        # Luu ket qua
        # ----------------------------------------------------

        rows.append({

            "seed": seed,
            "frac": frac,
            "n_cal": n_cal,

            # Threshold
            "t_block": t_block,
            "t_limit": t_limit,

            # Baseline
            "base_fbr": base[b].mean(),
            "base_recall": base[a].mean(),

            # Benign
            "benign_blocked": block[b].mean(),
            "benign_limited": limit[b].mean(),
            "benign_passed": passed[b].mean(),

            # Attack
            "attack_blocked": block[a].mean(),
            "attack_limited": limit[a].mean(),
            "attack_passed": passed[a].mean(),
        })


        # ----------------------------------------------------
        # In moc thoi gian calibration cho PRIMARY = 10%
        # ----------------------------------------------------

        if (
            frac == PRIMARY
            and seed == SEEDS[0]
        ):

            print(
                "\nHieu chinh bang benign truoc luc:",
                pd.Timestamp(
                    ts[
                        order[n_cal - 1]
                    ]
                )
            )


        # ----------------------------------------------------
        # Ket qua theo family
        # Chi lay PRIMARY = 10%
        # ----------------------------------------------------

        if frac == PRIMARY:

            d = pd.DataFrame({

                "family":
                    te.loc[
                        ev,
                        "family"
                    ].to_numpy(),

                "baseline":
                    base[ev],

                "blocked":
                    block[ev],

                "limited":
                    limit[ev],

                "passed":
                    passed[ev],
            })

            fam_rows.append(
                d.groupby("family")
                .mean()
                .reset_index()
                .assign(seed=seed)
            )


# ============================================================
# SAVE FULL RESULTS
# ============================================================

res = pd.DataFrame(rows)

res.to_csv(
    RES / "variant_v2_results.csv",
    index=False
)

fam_all = pd.concat(
    fam_rows,
    ignore_index=True
)

fam_all.to_csv(
    RES / "variant_v2_per_family.csv",
    index=False
)


# ============================================================
# OUTPUT DE DOC
# ============================================================

pd.set_option(
    "display.width",
    200
)


# ------------------------------------------------------------
# 1. So sanh 2%, 5%, 10%
# ------------------------------------------------------------

summary_cols = [
    "benign_blocked",
    "benign_limited",
    "benign_passed",
    "attack_blocked",
    "attack_limited",
    "attack_passed",
]

summary = (
    res.groupby("frac")[summary_cols]
    .mean()
    * 100
)

summary.index = [
    f"{x * 100:.0f}%"
    for x in summary.index
]

summary = summary.rename(
    columns={
        "benign_blocked": "Benign BLOCK",
        "benign_limited": "Benign LIMIT",
        "benign_passed": "Benign PASS",
        "attack_blocked": "Attack BLOCK",
        "attack_limited": "Attack LIMIT",
        "attack_passed": "Attack PASS",
    }
)


print(
    "\n========== SO SANH CALIBRATION =========="
)

print(
    summary.T
    .round(2)
    .to_string()
)


# ------------------------------------------------------------
# 2. Ket qua chinh: PRIMARY = 10%
# ------------------------------------------------------------

primary = (
    res[
        res["frac"] == PRIMARY
    ]
    .mean(numeric_only=True)
)


print(
    "\n========== KET QUA CHINH (10%) =========="
)

print(
    f"""
Nguong:
  LIMIT >= {primary['t_limit']:.4f}
  BLOCK >= {primary['t_block']:.4f}

BASELINE:
  Benign bi chan nham : {primary['base_fbr'] * 100:.2f}%
  Attack phat hien    : {primary['base_recall'] * 100:.2f}%

VARIANT V2:

              BLOCK      LIMIT      PASS
BENIGN       {primary['benign_blocked'] * 100:6.2f}%     {primary['benign_limited'] * 100:6.2f}%    {primary['benign_passed'] * 100:6.2f}%
ATTACK       {primary['attack_blocked'] * 100:6.2f}%     {primary['attack_limited'] * 100:6.2f}%    {primary['attack_passed'] * 100:6.2f}%
"""
)


# ------------------------------------------------------------
# 3. Theo tung family
# ------------------------------------------------------------

fam = (
    fam_all
    .groupby("family")[
        [
            "baseline",
            "blocked",
            "limited",
            "passed"
        ]
    ]
    .mean()
    * 100
)

fam = fam.rename(
    columns={
        "baseline": "Baseline",
        "blocked": "BLOCK",
        "limited": "LIMIT",
        "passed": "PASS",
    }
)


print(
    "\n========== THEO LOAI TRAFFIC =========="
)

print(
    fam.round(2)
    .to_string()
)