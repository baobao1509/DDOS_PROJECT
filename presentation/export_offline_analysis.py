"""Export scores and EDA from saved DT023 artifacts."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from variant_v2_mlp import load_inputs


def main():
    results = ROOT / "results"
    features = json.loads((results / "mlp_features.json").read_text())
    frames = {
        split: pd.read_parquet(ROOT / "data" / "processed" / f"{split}.parquet")
        for split in ("train", "test")
    }
    test = frames["test"]
    labels, scores, _ = load_inputs()
    np.testing.assert_array_equal(labels, test["y"].to_numpy())
    scored = test[["Timestamp", "family", "y"]].copy()
    scored.insert(0, "row_id", np.arange(len(scored)))
    scored["score"] = scores.astype(np.float64)
    scored.to_csv(results / "mlp_test_scores.csv", index=False)

    histogram = []
    for feature in ("Flow Duration", "Flow Packets/s", "Flow Bytes/s"):
        pooled = np.concatenate([frame[feature].to_numpy(dtype=float) for frame in frames.values()])
        positive = pooled[np.isfinite(pooled) & (pooled > 0)]
        edges = np.geomspace(positive.min(), positive.max(), 31)
        for split, frame in frames.items():
            for y, group in frame.groupby("y", sort=True):
                values = group[feature].to_numpy(dtype=float)
                finite = np.isfinite(values)
                counts, _ = np.histogram(values[finite & (values > 0)], bins=edges)
                specials = {
                    "negative": np.count_nonzero(finite & (values < 0)),
                    "zero": np.count_nonzero(finite & (values == 0)),
                    "nonfinite": np.count_nonzero(~finite),
                }
                assert counts.sum() + sum(specials.values()) == len(values)
                histogram.extend(
                    (split, feature, y, "positive_log", i, left, right, count)
                    for i, (left, right, count) in enumerate(zip(edges[:-1], edges[1:], counts))
                )
                histogram.extend(
                    (split, feature, y, kind, "", "", "", count)
                    for kind, count in specials.items()
                )
    columns = ["split", "feature", "y", "bin_type", "bin_index", "bin_left", "bin_right", "count"]
    pd.DataFrame(histogram, columns=columns).to_csv(results / "eda_log_histograms.csv", index=False)
    for split, frame in frames.items():
        correlation = frame[features].corr(method="pearson")
        correlation.to_csv(results / f"eda_correlation_{split}.csv", index_label="feature")


if __name__ == "__main__":
    main()
