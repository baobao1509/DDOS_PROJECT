import pandas as pd
from pathlib import Path

root = Path(__file__).resolve().parent.parent
folder = root / "data/raw/CSV-03-11/03-11"

for path in sorted(folder.glob("*.csv")):
    print(f"\n=== {path.name} ===")
    try:
        reader = pd.read_csv(
            path,
            usecols=lambda c: c.strip() in {"Timestamp", "Label"},
            chunksize=200_000,
            low_memory=False,
        )

        total = 0
        labels = {}
        first_time = None
        last_time = None

        for chunk in reader:
            chunk.columns = chunk.columns.str.strip()
            total += len(chunk)

            counts = chunk["Label"].astype(str).str.strip().value_counts()
            for label, count in counts.items():
                labels[label] = labels.get(label, 0) + int(count)

            ts = pd.to_datetime(
                chunk["Timestamp"].astype(str).str.strip(),
                errors="coerce",
            ).dropna()

            if not ts.empty:
                lo, hi = ts.min(), ts.max()
                first_time = lo if first_time is None else min(first_time, lo)
                last_time = hi if last_time is None else max(last_time, hi)

        print("Số dòng:", total)
        print("Nhãn:", labels)
        print("Timestamp đầu/cuối:", first_time, "/", last_time)

    except Exception as e:
        print("Lỗi:", repr(e))
