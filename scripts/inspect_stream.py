
from pathlib import Path
import json

import pandas as pd

DATA_PATH = Path("data/processed/test.parquet")
OUT_PATH = Path("results/stream_inspection.json")

def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy {DATA_PATH}. "
            "Hãy kiểm tra thư mục hiện tại và file parquet."
        )

    df = pd.read_parquet(DATA_PATH)

    print("=== THÔNG TIN DỮ LIỆU ===")
    print("Số dòng:", len(df))
    print("Số cột:", len(df.columns))
    print("Các cột liên quan:",
          [c for c in df.columns
           if c.lower() in {"timestamp", "label", "y", "family"}])

    # Kiểm tra tên cột thời gian
    ts_col = next(
        (c for c in df.columns if c.lower() == "timestamp"),
        None
    )
    if ts_col is None:
        raise ValueError(
            "Không có cột Timestamp. "
            "Cần kiểm tra bước build_dataset.py."
        )

    # Tìm nhãn nhị phân hoặc nhãn gốc
    label_col = next(
        (c for c in df.columns if c.lower() in {"y", "label"}),
        None
    )
    if label_col is None:
        raise ValueError(
            "Không tìm thấy cột y hoặc Label. "
            "Hãy kiểm tra tên cột trong parquet."
        )

    # Phân tích timestamp, không sửa file gốc
    ts = pd.to_datetime(df[ts_col], errors="coerce")
    valid = ts.notna()

    print("\n=== TIMESTAMP ===")
    print("Kiểu dữ liệu gốc:", str(df[ts_col].dtype))
    print("Timestamp hợp lệ:", int(valid.sum()))
    print("Timestamp lỗi:", int((~valid).sum()))

    if valid.sum() == 0:
        raise ValueError("Không có Timestamp hợp lệ.")

    times = ts[valid]
    print("Thời điểm đầu:", str(times.min()))
    print("Thời điểm cuối:", str(times.max()))
    print("Khoảng thời gian:",
          str(times.max() - times.min()))
    print("Timestamp duy nhất:", int(times.nunique()))

    # Phân bố số flow theo giây
    per_second = (
        pd.DataFrame({"timestamp": times})
        .assign(second=lambda x: x["timestamp"].dt.floor("s"))
        .groupby("second")
        .size()
    )

    print("\n=== MẬT ĐỘ FLOW / GIÂY ===")
    print("Số giây có dữ liệu:", len(per_second))
    print("Trung bình:", round(float(per_second.mean()), 2))
    print("Trung vị:", round(float(per_second.median()), 2))
    print("P95:", round(float(per_second.quantile(0.95)), 2))
    print("Lớn nhất:", int(per_second.max()))

    # Phân bố nhãn
    labels = df.loc[valid, label_col]
    print("\n=== PHÂN BỐ NHÃN ===")
    print(labels.value_counts(dropna=False).to_string())

    # Kiểm tra thứ tự timestamp trong file ban đầu
    monotonic = times.is_monotonic_increasing
    print("\nTimestamp tăng dần trong file:", monotonic)

    report = {
        "input": str(DATA_PATH),
        "rows": int(len(df)),
        "timestamp_column": ts_col,
        "label_column": label_col,
        "valid_timestamp_rows": int(valid.sum()),
        "invalid_timestamp_rows": int((~valid).sum()),
        "timestamp_unique": int(times.nunique()),
        "start": str(times.min()),
        "end": str(times.max()),
        "duration_seconds": float(
            (times.max() - times.min()).total_seconds()
        ),
        "monotonic_in_file": bool(monotonic),
        "seconds_with_data": int(len(per_second)),
        "flows_per_second_mean": float(per_second.mean()),
        "flows_per_second_median": float(per_second.median()),
        "flows_per_second_p95": float(per_second.quantile(0.95)),
        "flows_per_second_max": int(per_second.max()),
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("\nĐã lưu báo cáo:", OUT_PATH)

if __name__ == "__main__":
    main()
