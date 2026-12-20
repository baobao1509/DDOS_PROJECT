"""Calibration/evaluation MLP offline: python scripts/variant_v2_mlp.py.

Giữ methodology variant_v2.py: earliest BENIGN, stable sort, quantile linear,
strict >, loại calibration BENIGN khỏi evaluation; không chọn mốc bằng ATTACK.
"""
import json
from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from mlp import evaluate

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FRACTIONS = (0.02, 0.05, 0.10)
BLOCK_FBR = 0.01
LIMIT_FBR = 0.05
V2_TARGET = 0.015
# Sai khác tuyệt đối > 0.0001 (0.01 điểm phần trăm) cần kiểm tra pipeline.
METRIC_TOLERANCE = 1e-4
METRICS = ("precision", "recall", "f1", "pr_auc", "roc_auc", "false_block_rate")


def load_inputs():
    paths = [RESULTS / "mlp_model.keras", RESULTS / "mlp_scaler.joblib",
             RESULTS / "mlp_features.json", ROOT / "data/processed/test.parquet"]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    features = json.loads(paths[2].read_text(encoding="utf-8"))
    if (not isinstance(features, list) or len(features) != 65
            or not all(isinstance(c, str) for c in features) or len(set(features)) != 65):
        raise ValueError("mlp_features.json phải là danh sách 65 tên feature duy nhất")
    forbidden = {"Source Port", "Destination Port", "Inbound", "Timestamp",
                 "label_raw", "family", "src_file", "y"}
    if forbidden.intersection(features):
        raise ValueError(f"Feature không hợp lệ: {forbidden.intersection(features)}")
    frame = pd.read_parquet(paths[3])
    if not frame.columns.is_unique:
        raise ValueError("Test có tên cột trùng")
    missing = set(features + ["Timestamp", "y", "label_raw"]) - set(frame.columns)
    if missing:
        raise ValueError(f"Test thiếu cột: {sorted(missing)}")
    if frame["y"].isna().any() or not frame["y"].isin([0, 1]).all():
        raise ValueError("Nhãn y phải là 0/1, không được thiếu")
    if frame["label_raw"].isna().any() or not np.array_equal(
            frame["y"], (frame["label_raw"] != "BENIGN").astype("int8")):
        raise ValueError("Nhãn không khớp BENIGN=0, ATTACK=1")
    y = frame["y"].to_numpy(dtype=np.int8)
    if len(np.unique(y)) != 2:
        raise ValueError("Test cần đủ hai class")
    # Không drop/zero-fill: dừng nếu dữ liệu khác bộ test sạch đã đánh giá.
    x = frame.loc[:, features]
    invalid = ~np.isfinite(x.to_numpy(dtype=np.float64)).all(axis=1)
    print(f"Test: {len(frame)} dòng; BENIGN={int((y == 0).sum())}; "
          f"ATTACK={int((y == 1).sum())}; NaN/Inf={int(invalid.sum())}", flush=True)
    if invalid.any():
        raise ValueError(f"Test có {int(invalid.sum())} dòng feature NaN/Inf; không zero-fill")
    timestamps = pd.to_datetime(frame["Timestamp"], errors="raise")
    if timestamps.isna().any():
        raise ValueError("Timestamp có NaT")
    scaler = joblib.load(paths[1])
    if not isinstance(scaler, StandardScaler) or scaler.n_features_in_ != 65:
        raise ValueError("Artifact scaler phải là StandardScaler đã fit trên 65 features")
    if not hasattr(scaler, "feature_names_in_") or list(scaler.feature_names_in_) != features:
        raise ValueError("Thứ tự features của scaler khác mlp_features.json")
    scaled = scaler.transform(x).astype(np.float32)
    if not np.isfinite(scaled).all():
        raise ValueError("NaN/Inf sau transform/cast float32")

    import tensorflow as tf
    model = tf.keras.models.load_model(paths[0], compile=False)
    if tuple(model.input_shape[1:]) != (65,) or tuple(model.output_shape[1:]) != (1,):
        raise ValueError("Model phải nhận 65 features và trả một score")
    if getattr(model.layers[-1].activation, "__name__", None) != "sigmoid":
        raise ValueError("Output model phải dùng sigmoid")
    # Sigmoid đã nằm trong model; không áp dụng sigmoid thêm lần nữa.
    # Điểm nghi ngờ 0–1 chưa được khẳng định là calibrated probability.
    score = model.predict(scaled, batch_size=1024, verbose=0).ravel()
    if len(score) != len(y) or not np.isfinite(score).all() or ((score < 0) | (score > 1)).any():
        raise ValueError("Output model không phải điểm nghi ngờ 0–1 hợp lệ")
    return y, score, timestamps.to_numpy()


def distribution(y, score):
    stats = {}
    print("\n=== MLP SCORE DISTRIBUTION (điểm nghi ngờ; chỉ diagnose) ===")
    for label, name, quantiles, names in (
        (0, "BENIGN", [0, .5, .9, .95, .99, 1], ["min", "P50", "P90", "P95", "P99", "max"]),
        (1, "ATTACK", [0, .01, .05, .5, 1], ["min", "P1", "P5", "P50", "max"]),
    ):
        stats[name] = dict(zip(names, map(float, np.quantile(score[y == label], quantiles))))
        print(name + ": " + ", ".join(f"{k}={v:.10g}" for k, v in stats[name].items()))
    return stats


def compare_baseline(metrics):
    path = RESULTS / "mlp_results.json"
    if not path.exists():
        warnings.warn("Không có mlp_results.json để đối chiếu baseline cũ", stacklevel=2)
        return {"status": "missing_reference"}
    saved = json.loads(path.read_text(encoding="utf-8"))
    differences = {k: metrics[k] - float(saved[k]) for k in METRICS}
    mismatch = any(abs(v) > METRIC_TOLERANCE for v in differences.values())
    if mismatch:
        warnings.warn(f"Baseline khác artifacts cũ quá {METRIC_TOLERANCE}: {differences}. "
                      "Kiểm tra model/scaler/features/test; không chỉnh threshold.", stacklevel=2)
    else:
        print(f"Baseline khớp mlp_results.json trong tolerance={METRIC_TOLERANCE}")
    return {"status": "warning" if mismatch else "matched",
            "absolute_tolerance": METRIC_TOLERANCE, "signed_differences": differences}


def calibrate(benign_scores):
    # Giống variant_v2.py: np.quantile mặc định method='linear', không xử lý
    # ties bằng jitter hay đổi rank. Threshold chỉ phụ thuộc BENIGN calibration.
    t_block = float(np.quantile(benign_scores, 1 - BLOCK_FBR))
    t_limit = min(float(np.quantile(benign_scores, 1 - LIMIT_FBR)), t_block)
    diagnostics = {}
    for name, threshold, q in (("limit", t_limit, .95), ("block", t_block, .99)):
        equal_count = int((benign_scores == threshold).sum())
        sorted_scores = np.sort(benign_scores)
        rank = (len(sorted_scores) - 1) * q
        lo, hi = int(np.floor(rank)), int(np.ceil(rank))
        # Count duplicates at the observations bracketing the interpolated quantile.
        endpoint_ties = max(int((benign_scores == sorted_scores[i]).sum()) for i in (lo, hi))
        diagnostics[name] = {
            "scores_equal_threshold": equal_count,
            "quantile_endpoint_max_tie_count": endpoint_ties,
            "calibration_rate_strictly_above": float((benign_scores > threshold).mean()),
        }
        print(f"{name}: bằng mốc={equal_count}, ties tại quantile={endpoint_ties}, "
              f"calibration score > mốc={diagnostics[name]['calibration_rate_strictly_above']:.6%}")
        if equal_count > 1 or endpoint_ties > 1:
            print("  Có ties: giữ nguyên quantile và strict >; tỷ lệ thực có thể khác 1%/5%.")
    return t_limit, t_block, diagnostics


def evaluate_v2(y, score, timestamps, fraction, order):
    n_cal = int(len(order) * fraction)
    if n_cal < 1:
        raise ValueError(f"Không đủ BENIGN cho observation={fraction}")
    cal = np.zeros(len(y), dtype=bool)
    cal[order[:n_cal]] = True
    ev = ~cal
    if (y[cal] != 0).any() or (cal & ev).any():
        raise AssertionError("Calibration phải chỉ gồm BENIGN và tách biệt evaluation")
    print(f"\n=== V2 - {fraction:.0%} BENIGN OBSERVATION ===")
    t_limit, t_block, diagnostics = calibrate(score[cal])
    block = score > t_block
    limit = (score > t_limit) & ~block
    passed = ~(block | limit)
    # RF cũ dùng >=0.5; MLP dùng >0.5 nhất quán scripts/mlp.py và yêu cầu.
    baseline_block = score > 0.5
    b, a = ev & (y == 0), ev & (y == 1)
    if not b.any() or not a.any():
        raise ValueError("Evaluation subset cần đủ hai class")
    row = {
        "observation_fraction": fraction, "n_calibration_benign": n_cal,
        "calibration_start": pd.Timestamp(timestamps[order[0]]).isoformat(),
        "calibration_end": pd.Timestamp(timestamps[order[n_cal - 1]]).isoformat(),
        "t_limit": t_limit, "t_block": t_block,
        "n_evaluation_benign": int(b.sum()), "n_evaluation_attack": int(a.sum()),
        "baseline_false_block_rate": float(baseline_block[b].mean()),
        "baseline_attack_block_rate": float(baseline_block[a].mean()),
    }
    for name, mask in (("benign", b), ("attack", a)):
        for action, decision in (("passed", passed), ("limited", limit), ("blocked", block)):
            row[f"{name}_{action}"] = int(decision[mask].sum())
        prefix = f"v2_{name}_"
        row[prefix + "pass_rate"] = float(passed[mask].mean())
        row[prefix + "limit_rate"] = float(limit[mask].mean())
        row["v2_false_block_rate" if name == "benign" else prefix + "block_rate"] = float(block[mask].mean())
    row["target_false_block_pass"] = row["v2_false_block_rate"] <= V2_TARGET
    print(f"n_cal={n_cal}; {row['calibration_start']} → {row['calibration_end']}")
    print(f"t_limit={t_limit:.12g}; t_block={t_block:.12g}")
    print(f"Baseline cùng subset: false block={row['baseline_false_block_rate']:.6%}; "
          f"attack block={row['baseline_attack_block_rate']:.6%}")
    for name in ("benign", "attack"):
        print(f"{name.upper()}: PASS={row[name+'_passed']}, LIMIT={row[name+'_limited']}, "
              f"BLOCK={row[name+'_blocked']}")
        block_key = "v2_false_block_rate" if name == "benign" else "v2_attack_block_rate"
        print(f"  PASS={row['v2_'+name+'_pass_rate']:.6%}; "
              f"LIMIT={row['v2_'+name+'_limit_rate']:.6%}; BLOCK={row[block_key]:.6%}")
    print("PASS TARGET" if row["target_false_block_pass"] else "FAIL TARGET")
    return row, diagnostics


def main():
    print("Load artifacts MLP; chỉ transform/predict, không fit/retrain", flush=True)
    y, score, timestamps = load_inputs()
    stats = distribution(y, score)
    baseline = evaluate(y, score)
    print("\n=== MLP BASELINE @ 0.5 (toàn bộ test; strict >) ===")
    print(json.dumps(baseline, indent=2, ensure_ascii=False))
    comparison = compare_baseline(baseline)
    baseline_targets = {
        "recall_ge_0.95": baseline["recall"] >= .95,
        "false_block_rate_le_0.01": baseline["false_block_rate"] <= .01,
        "pr_auc_ge_0.95": baseline["pr_auc"] >= .95,
    }
    pos = np.flatnonzero(y == 0)
    order = pos[np.argsort(timestamps[pos], kind="stable")]
    rows, ties = [], {}
    for fraction in FRACTIONS:
        row, diagnostics = evaluate_v2(y, score, timestamps, fraction, order)
        rows.append(row)
        ties[str(fraction)] = diagnostics
    print("\n=== TARGET CHECK ===")
    for name, passed in baseline_targets.items():
        print(f"Baseline {name}: {'PASS TARGET' if passed else 'FAIL TARGET'}")
    primary = rows[-1]
    print(f"10% observation: false_block_rate={primary['v2_false_block_rate']:.6%}; target <=1.5%; "
          + ("PASS TARGET" if primary["target_false_block_pass"] else "FAIL TARGET"))
    confirmation = (
        "Scaler không fit lại; MLP không retrain/update weights; threshold chỉ từ earliest "
        "BENIGN theo Timestamp; calibration BENIGN bị exclude khỏi evaluation; "
        "ATTACK chỉ dùng đánh giá/diagnose, không chọn threshold."
    )
    # Giống RF v2: evaluation giữ TẤT CẢ ATTACK, kể cả attack trước calibration end.
    # Đây là protocol offline; không tuyên bố evaluation chỉ là traffic tương lai.
    summary = {
        "baseline_full_test": baseline, "baseline_comparison": comparison,
        "baseline_targets": baseline_targets, "score_distribution": stats,
        "v2": rows, "ties": ties, "quantile_method": "linear (NumPy default)",
        "v2_false_block_target": V2_TARGET, "leakage_confirmation": confirmation,
        "evaluation_protocol": "Exclude calibration BENIGN only; retain all ATTACK (same as RF v2)",
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(RESULTS / "mlp_v2_results.csv", index=False)
    (RESULTS / "mlp_v2_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    print("\n" + confirmation)
    print("Protocol RF v2: giữ toàn bộ ATTACK, kể cả trước calibration end.")
    print("Đã lưu results/mlp_v2_results.csv và results/mlp_v2_summary.json")


if __name__ == "__main__":
    main()
