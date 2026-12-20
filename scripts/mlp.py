"""MLP offline, chạy từ project root: python scripts/mlp.py."""
import ast
import json
from pathlib import Path
import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SEED = 42
VALIDATION_FRACTION = 0.2


def select_features(train, test):
    # Không import baseline: module đó train RF và ghi artifacts ngay khi import.
    # Đọc trực tiếp các hằng số, sau đó áp dụng đúng logic Set A của baseline.py.
    source = ROOT / "scripts/baseline.py"
    constants = {}
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {"META", "PORTS", "DIRECTION"}:
                    constants[target.id] = ast.literal_eval(node.value)
    if set(constants) != {"META", "PORTS", "DIRECTION"}:
        raise ValueError("Không đọc được META/PORTS/DIRECTION từ baseline.py")
    for name, frame in (("train", train), ("test", test)):
        if not frame.columns.is_unique:
            raise ValueError(f"{name}: tên cột bị trùng")
        missing = constants["META"] - set(frame.columns)
        if missing:
            raise ValueError(f"{name}: thiếu metadata {sorted(missing)}")
    all_feat = [c for c in train.columns if c not in constants["META"]]
    const = [c for c in all_feat if train[c].nunique() == 1]
    features = [c for c in all_feat if c not in const + constants["PORTS"] + constants["DIRECTION"]]
    if len(features) != 65:
        raise ValueError(f"Set A phải có 65 features, nhận được {len(features)}")
    if set(features) & {"Source Port", "Destination Port", "Inbound"}:
        raise ValueError("Set A chứa port hoặc Inbound")
    test_features = [c for c in test.columns if c not in constants["META"]
                     and c not in const + constants["PORTS"] + constants["DIRECTION"]]
    if set(features) != set(test_features):
        raise ValueError(f"Feature train/test lệch: thiếu={set(features)-set(test_features)}, "
                         f"thừa={set(test_features)-set(features)}")
    # Đối chiếu artifact baseline nếu có để phát hiện lệch thứ tự/feature RF.
    config = RESULTS / "baseline_config.json"
    if config.exists():
        saved = json.loads(config.read_text(encoding="utf-8"))["feature_sets"]["A_behavior"]
        if features != saved:
            raise ValueError("Set A khác feature/order trong baseline_config.json")
    return features


def prepare_data(frame, features, name):
    if frame["y"].isna().any() or not frame["y"].isin([0, 1]).all():
        raise ValueError(f"{name}: y phải là 0/1 và không được thiếu")
    if frame["label_raw"].isna().any():
        raise ValueError(f"{name}: label_raw bị thiếu")
    expected = (frame["label_raw"] != "BENIGN").astype("int8")
    if not np.array_equal(frame["y"], expected):
        raise ValueError(f"{name}: nhãn không khớp BENIGN=0, ATTACK=1")
    # build_dataset.py đã replace Inf -> NaN rồi dropna; giữ cùng chính sách.
    # Không zero-fill, không resample và không ghi lại parquet.
    values = frame[features].to_numpy(dtype=np.float64)
    valid = np.isfinite(values).all(axis=1)
    dropped = int((~valid).sum())
    print(f"{name}: loại {dropped}/{len(frame)} dòng NaN/Inf", flush=True)
    x = frame.loc[valid, features].copy()
    y = frame.loc[valid, "y"].to_numpy(dtype=np.int8)
    counts = {int(c): int((y == c).sum()) for c in (0, 1)}
    print(f"{name}: BENIGN={counts[0]}, ATTACK={counts[1]}", flush=True)
    if min(counts.values()) == 0:
        raise ValueError(f"{name}: cần đủ hai class để train/đánh giá AUC")
    return x, y, dropped


def evaluate(y, score):
    if not np.isfinite(score).all():
        raise ValueError("Điểm nghi ngờ chứa NaN/Inf")
    pred = (score > 0.5).astype(np.int8)
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(y, pred, labels=[0, 1]).ravel())
    return {
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        # Average precision, cùng định nghĩa pr_auc trong baseline.py.
        "pr_auc": float(average_precision_score(y, score)),
        "roc_auc": float(roc_auc_score(y, score)),
        "false_block_rate": fp / (tn + fp),
        "confusion_matrix": {"TN": tn, "FP": fp, "FN": fn, "TP": tp},
    }


def main():
    print("[1/6] Đọc train/test cố định", flush=True)
    frames = []
    for name in ("train", "test"):
        path = ROOT / f"data/processed/{name}.parquet"
        if not path.is_file():
            raise FileNotFoundError(path)
        frames.append(pd.read_parquet(path))
    train, test = frames
    features = select_features(train, test)
    print(f"[2/6] Set A: {len(features)} features, giữ đúng thứ tự baseline", flush=True)
    x_train, y_train, dropped_train = prepare_data(train, features, "train")
    x_test, y_test, dropped_test = prepare_data(test, features, "test")

    try:
        import tensorflow as tf
    except ModuleNotFoundError as exc:
        if exc.name != "tensorflow":
            raise
        raise RuntimeError(
            "Thiếu TensorFlow; chưa train, chưa tạo model/metric. Cài bằng:\n"
            f"{sys.executable} -m pip install tensorflow"
        ) from exc
    np.random.seed(SEED)
    tf.keras.utils.set_random_seed(SEED)

    print("[3/6] StandardScaler: fit CHỈ trên X_train", flush=True)
    scaler = StandardScaler()
    x_train = scaler.fit_transform(x_train).astype(np.float32)
    x_test = scaler.transform(x_test).astype(np.float32)
    if not np.isfinite(x_train).all() or not np.isfinite(x_test).all():
        raise ValueError("NaN/Inf sau scaling/cast float32; dừng thay vì zero-fill")

    # validation_split lấy 20% cuối TRAIN trước shuffle; test chỉ dùng đánh giá cuối.
    split_at = int(len(y_train) * (1 - VALIDATION_FRACTION))
    for name, labels in (("fit", y_train[:split_at]), ("validation", y_train[split_at:])):
        print(f"{name}: BENIGN={int((labels == 0).sum())}, ATTACK={int((labels == 1).sum())}")
        if len(np.unique(labels)) != 2:
            raise ValueError(f"{name} cần đủ hai class; kiểm tra thứ tự train")
    # Cân bằng đóng góp loss do train lệch class; không thay đổi sampling.
    # Tính trọng số chỉ trên phần thực sự fit, không dựa vào validation/test.
    weights = compute_class_weight("balanced", classes=np.array([0, 1]), y=y_train[:split_at])
    class_weight = {i: float(w) for i, w in enumerate(weights)}
    print(f"class_weight={class_weight}: cân bằng loss, không resample", flush=True)
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(65,)),
        tf.keras.layers.Dense(128, activation="relu"),
        tf.keras.layers.Dropout(0.2),
        tf.keras.layers.Dense(64, activation="relu"),
        tf.keras.layers.Dropout(0.2),
        tf.keras.layers.Dense(32, activation="relu"),
        # Sigmoid cho binary classification, tạo điểm nghi ngờ 0–1;
        # score chưa được chứng minh là calibrated probability.
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])
    model.compile(optimizer="adam", loss="binary_crossentropy")
    early_stop = tf.keras.callbacks.EarlyStopping(
        monitor="val_loss", patience=5, restore_best_weights=True,
    )
    print("[4/6] Train tối đa 50 epochs; EarlyStopping theo validation loss", flush=True)
    started = time.perf_counter()
    history = model.fit(
        x_train, y_train, epochs=50, batch_size=1024,
        validation_split=VALIDATION_FRACTION, shuffle=True,
        class_weight=class_weight, callbacks=[early_stop], verbose=2,
    )
    fit_seconds = time.perf_counter() - started
    print("[5/6] Đánh giá test: điểm nghi ngờ > 0.5 => ATTACK/BLOCK", flush=True)
    score = model.predict(x_test, batch_size=1024, verbose=0).ravel()
    metrics = evaluate(y_test, score)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"Chặn nhầm BENIGN: {metrics['false_block_rate']:.6%}")
    results = {
        **metrics, "threshold": 0.5, "decision_rule": "score > 0.5",
        "score_name": "điểm nghi ngờ", "pr_auc_method": "average_precision",
        "seed": SEED, "n_features": len(features),
        "train_rows": len(y_train), "test_rows": len(y_test),
        "invalid_rows_dropped": {"train": dropped_train, "test": dropped_test},
        "validation_fraction_of_train": VALIDATION_FRACTION,
        "class_weight": class_weight, "epochs_run": len(history.history["loss"]),
        "best_epoch": int(np.argmin(history.history["val_loss"])) + 1,
        "fit_seconds": fit_seconds, "tensorflow_version": tf.__version__,
    }
    print("[6/6] Lưu artifacts MLP", flush=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    model.save(RESULTS / "mlp_model.keras")
    joblib.dump(scaler, RESULTS / "mlp_scaler.joblib")
    (RESULTS / "mlp_features.json").write_text(
        json.dumps(features, indent=2, ensure_ascii=False), encoding="utf-8")
    pd.DataFrame(history.history).rename_axis("epoch_index").to_csv(RESULTS / "mlp_history.csv")
    (RESULTS / "mlp_results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
