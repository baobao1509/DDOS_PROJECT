import argparse
import json
import pathlib
import time

import numpy as np
import pandas as pd

# Đường dẫn tuyệt đối dựa trên thư mục gốc project (~/ddos-project)
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW = BASE_DIR / "data" / "raw"
OUT = BASE_DIR / "data" / "processed"
RES = BASE_DIR / "results"

# Cột không đọc vào (định danh / trùng / kiểu chuỗi)
DROP = {
    "Unnamed: 0",
    "Flow ID",
    "Source IP",
    "Destination IP",
    "Fwd Header Length.1",
    "SimillarHTTP",
}
NONFEAT = {"Timestamp", "Label", "src_file"}
CHUNK = 500_000


def split_of(s):
    s = str(s)
    if "01-12" in s:
        return "train"
    if "03-11" in s:
        return "test"
    raise ValueError(f"Khong biet ngay cua: {s}")


def norm_label(x):
    x = str(x).strip()
    if x.startswith("DrDoS_"):
        x = x[len("DrDoS_") :]
    if x.lower() in ("udp-lag", "udplag"):
        x = "UDPLag"
    return x


def build_prob_maps(cap):
    label_file = RES / "label_counts_long.csv"
    if not label_file.exists() or label_file.stat().st_size == 0:
        raise FileNotFoundError(
            f"File {label_file} bi rong hoac khong ton tai. Hãy chay lại count_labels.py truoc!"
        )

    long = pd.read_csv(label_file)
    long["split"] = long["day"].map(split_of)
    tot = long.groupby(["split", "label_raw"])["count"].sum()
    pm = {"train": {}, "test": {}}
    for (sp, lab), n in tot.items():
        pm[sp][lab] = 1.0 if lab == "BENIGN" else min(1.0, cap / n)
    return pm


def sample_files(pm, seed):
    rng = np.random.default_rng(seed)
    parts = {"train": [], "test": []}
    files = sorted(RAW.rglob("*.csv"))

    if not files:
        raise FileNotFoundError(f"Khong tim thay file CSV nao trong {RAW}")

    for p in files:
        sp = split_of(p)
        t0 = time.time()
        reader = pd.read_csv(
            p,
            usecols=lambda c: c.strip() not in DROP,
            chunksize=CHUNK,
            low_memory=False,
        )
        kept = 0
        for ch in reader:
            ch.columns = ch.columns.str.strip()
            ch["Label"] = ch["Label"].astype(str).str.strip()
            prob = ch["Label"].map(pm[sp]).to_numpy(dtype=float)
            if np.isnan(prob).any():
                bad = ch.loc[np.isnan(prob), "Label"].unique()
                raise ValueError(f"Nhan la chua co trong counts: {bad}")
            s = ch.loc[rng.random(len(ch)) < prob].copy()
            feat = [c for c in s.columns if c not in NONFEAT]
            s[feat] = s[feat].apply(pd.to_numeric, errors="coerce")
            s["src_file"] = p.name
            parts[sp].append(s)
            kept += len(s)
        print(f"[{sp}] {p.name}: giu {kept:,} dong ({time.time() - t0:.0f}s)")
    return parts


def clean(df, stats):
    df = df.rename(columns={"Label": "label_raw"})
    df["family"] = df["label_raw"].map(norm_label)
    df["y"] = (df["family"] != "BENIGN").astype("int8")
    feat = [
        c
        for c in df.columns
        if c not in {"Timestamp", "label_raw", "src_file", "family", "y"}
    ]

    stats["sampled"] = len(df)
    df[feat] = df[feat].replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=feat)
    stats["dropped_nan_inf"] = stats["sampled"] - len(df)

    df[feat] = df[feat].astype("float32")
    df["_h"] = pd.util.hash_pandas_object(df[feat], index=False).to_numpy()

    # Cùng feature nhưng khác nhãn -> mâu thuẫn, đếm để báo cáo
    stats["conflicting_label_hashes"] = int(
        (df.groupby("_h")["y"].nunique() > 1).sum()
    )

    n = len(df)
    df = df.drop_duplicates("_h")
    stats["dropped_duplicates"] = n - len(df)
    return df.reset_index(drop=True), feat


def main(cap, seed):
    OUT.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)

    pm = build_prob_maps(cap)
    parts = sample_files(pm, seed)

    stats = {"train": {}, "test": {}}
    data = {}
    for sp in ("train", "test"):
        raw = pd.concat(parts[sp], ignore_index=True)
        data[sp], feat = clean(raw, stats[sp])

    # Chống rò rỉ: bỏ khỏi test những dòng có feature giống train
    n = len(data["test"])
    data["test"] = data["test"][~data["test"]["_h"].isin(data["train"]["_h"])]
    stats["test"]["removed_leak_from_train"] = n - len(data["test"])

    for sp in ("train", "test"):
        df = data[sp].drop(columns="_h").reset_index(drop=True)
        df.to_parquet(OUT / f"{sp}.parquet", index=False)
        stats[sp]["final_rows"] = len(df)
        stats[sp]["benign_ratio"] = round(float((df["y"] == 0).mean()), 4)
        stats[sp]["by_family"] = df["family"].value_counts().to_dict()

    report = {
        "seed": seed,
        "cap_per_family_per_day": cap,
        "n_features": len(feat),
        "features": feat,
        "stats": stats,
    }
    (RES / "preprocess_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {"seed": seed, "cap": cap, "stats": stats},
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=30000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    main(a.cap, a.seed)