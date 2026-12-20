from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
folder = ROOT / "data/raw/CSV-03-11/03-11"

for path in sorted(folder.glob("*.csv")):
    print(f"\n=== {path.name} ===")

    previous = None
    checked = 0
    out_of_order = 0
    first_time = None
    last_time = None

    reader = pd.read_csv(
        path,
        usecols=lambda c: c.strip() == "Timestamp",
        chunksize=200_000,
        low_memory=False,
    )

    for chunk in reader:
        chunk.columns = chunk.columns.str.strip()
        ts = pd.to_datetime(
            chunk["Timestamp"].astype(str).str.strip(),
            errors="coerce",
        ).dropna()

        if ts.empty:
            continue

        if first_time is None:
            first_time = ts.min()

        if previous is not None and ts.iloc[0] < previous:
            out_of_order += 1

        out_of_order += int((ts.diff().dropna() < pd.Timedelta(0)).sum())

        previous = ts.iloc[-1]
        last_time = ts.max()
        checked += len(ts)

    print("Timestamp hợp lệ:", checked)
    print("Số lần thời gian giảm:", out_of_order)
    print("Timestamp đầu/cuối:", first_time, "/", last_time)