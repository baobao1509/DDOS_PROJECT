from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
TEST_PATH = ROOT / "data/processed/test.parquet"
MODEL_PATH = ROOT / "results/rf_A_seed42.joblib"
OUT_EVENTS = ROOT / "results/stream_v2_events.csv"
OUT_SUMMARY = ROOT / "results/stream_v2_summary.json"

CAL_FRAC = 0.10

# Giữ đúng định nghĩa của variant_v2.py
BLOCK_FBR = 0.01
LIMIT_FBR = 0.05


def main():
    print("=== LOAD DỮ LIỆU VÀ MODEL ===")

    te = pd.read_parquet(TEST_PATH)

    bundle = joblib.load(MODEL_PATH)
    model = bundle["model"]
    features = bundle["features"]

    print("Số flow test:", len(te))
    print("Số feature:", len(features))

    # ---------------------------------------------------------
    # 1. Parse Timestamp
    # ---------------------------------------------------------
    te = te.copy()
    te["Timestamp"] = pd.to_datetime(
        te["Timestamp"],
        errors="coerce"
    )

    if te["Timestamp"].isna().any():
        raise ValueError("Có Timestamp không hợp lệ.")

    # ---------------------------------------------------------
    # 2. Chấm điểm nghi ngờ
    #
    # Chưa sort trước khi predict vì thứ tự không ảnh hưởng
    # predict_proba. Sau đó mới sort để mô phỏng stream.
    # ---------------------------------------------------------
    print("\nĐang tính điểm nghi ngờ...")

    te["score"] = model.predict_proba(
        te[features]
    )[:, 1]

    # ---------------------------------------------------------
    # 3. Tái tạo đúng cách hiệu chỉnh v2
    #
    # CHÚ Ý:
    # y chỉ được dùng ở đây để mô phỏng giả định
    # "benign sạch" của v2.
    # ---------------------------------------------------------
    benign = te[te["y"] == 0].sort_values(
        "Timestamp",
        kind="stable"
    )

    n_cal = int(len(benign) * CAL_FRAC)

    calibration = benign.iloc[:n_cal]

    if len(calibration) == 0:
        raise ValueError("Không có flow để hiệu chỉnh.")

    t_block = float(
        np.quantile(
            calibration["score"],
            1 - BLOCK_FBR
        )
    )

    t_limit = min(
        float(
            np.quantile(
                calibration["score"],
                1 - LIMIT_FBR
            )
        ),
        t_block
    )

    calibration_end = calibration["Timestamp"].max()

    print("\n=== HIỆU CHỈNH V2 ===")
    print("Số benign hiệu chỉnh:", n_cal)
    print("Kết thúc hiệu chỉnh:", calibration_end)
    print("mốc làm chậm:", t_limit)
    print("mốc chặn:", t_block)

    # Kiểm tra để tránh vô tình khác variant_v2.py
    expected_limit = 0.27
    expected_block = 0.5838

    if not np.isclose(t_limit, expected_limit, atol=1e-8):
        raise ValueError(
            f"mốc làm chậm khác kết quả cũ: "
            f"{t_limit} != {expected_limit}"
        )

    if not np.isclose(t_block, expected_block, atol=1e-8):
        raise ValueError(
            f"mốc chặn khác kết quả cũ: "
            f"{t_block} != {expected_block}"
        )

    # ---------------------------------------------------------
    # 4. Loại chính các flow benign đã dùng hiệu chỉnh
    #
    # Dùng index để khớp chính xác với variant_v2.py.
    # Tấn công xảy ra trong thời gian hiệu chỉnh vẫn được giữ.
    # ---------------------------------------------------------
    cal_index = calibration.index

    stream = te.loc[
        ~te.index.isin(cal_index)
    ].copy()

    # Bây giờ mới đưa dữ liệu về đúng thứ tự thời gian.
    stream = stream.sort_values(
        "Timestamp",
        kind="stable"
    ).reset_index(drop=True)

    # ---------------------------------------------------------
    # 5. Áp dụng v2
    # ---------------------------------------------------------
    stream["action"] = "pass"

    stream.loc[
        stream["score"] > t_limit,
        "action"
    ] = "limit"

    stream.loc[
        stream["score"] > t_block,
        "action"
    ] = "block"

    # Baseline để đối chứng
    stream["baseline_action"] = np.where(
        stream["score"] >= 0.5,
        "block",
        "pass"
    )

    # ---------------------------------------------------------
    # 6. Thống kê cơ bản
    # ---------------------------------------------------------
    benign_mask = stream["y"] == 0
    attack_mask = stream["y"] == 1

    summary = {
        "model": "RandomForest A_behavior seed42",
        "calibration_fraction": CAL_FRAC,
        "n_calibration_benign": int(n_cal),
        "calibration_end": str(calibration_end),
        "t_limit": t_limit,
        "t_block": t_block,
        "stream_rows": int(len(stream)),

        "v2_benign_blocked": float(
            (stream.loc[benign_mask, "action"] == "block").mean()
        ),
        "v2_benign_limited": float(
            (stream.loc[benign_mask, "action"] == "limit").mean()
        ),
        "v2_attack_blocked": float(
            (stream.loc[attack_mask, "action"] == "block").mean()
        ),
        "v2_attack_limited": float(
            (stream.loc[attack_mask, "action"] == "limit").mean()
        ),
        "v2_attack_passed": float(
            (stream.loc[attack_mask, "action"] == "pass").mean()
        ),

        "baseline_benign_blocked": float(
            (
                stream.loc[
                    benign_mask,
                    "baseline_action"
                ] == "block"
            ).mean()
        ),
        "baseline_attack_blocked": float(
            (
                stream.loc[
                    attack_mask,
                    "baseline_action"
                ] == "block"
            ).mean()
        ),
    }

    # ---------------------------------------------------------
    # 7. Lưu event stream
    # ---------------------------------------------------------
    keep = [
        "Timestamp",
        "family",
        "y",
        "score",
        "action",
        "baseline_action",
    ]

    stream[keep].to_csv(
        OUT_EVENTS,
        index=False
    )

    OUT_SUMMARY.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\n=== KIỂM TRA STREAM ===")
    print("Số flow được đánh giá:", len(stream))

    print("\nV2:")
    print(
        "  benign bị chặn:",
        round(summary["v2_benign_blocked"] * 100, 3),
        "%"
    )
    print(
        "  benign bị làm chậm:",
        round(summary["v2_benign_limited"] * 100, 3),
        "%"
    )
    print(
        "  tấn công bị chặn:",
        round(summary["v2_attack_blocked"] * 100, 3),
        "%"
    )
    print(
        "  tấn công bị làm chậm:",
        round(summary["v2_attack_limited"] * 100, 3),
        "%"
    )
    print(
        "  tấn công lọt:",
        round(summary["v2_attack_passed"] * 100, 3),
        "%"
    )

    print("\nBaseline cùng tập:")
    print(
        "  benign bị chặn:",
        round(
            summary["baseline_benign_blocked"] * 100,
            3
        ),
        "%"
    )
    print(
        "  tấn công bị chặn:",
        round(
            summary["baseline_attack_blocked"] * 100,
            3
        ),
        "%"
    )

    print("\nĐã lưu:")
    print(" ", OUT_EVENTS)
    print(" ", OUT_SUMMARY)


if __name__ == "__main__":
    main()
