import pathlib
import time
from collections import Counter
import pandas as pd

# Đường dẫn tuyệt đối chuẩn dựa trên vị trí script (~/ddos-project)
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW = BASE_DIR / "data" / "raw"
OUT_DIR = BASE_DIR / "results"
CHUNK = 1_000_000


def norm_label(x: str) -> str:
    """Chuẩn hóa tên nhãn giữa 2 ngày (chỉ đổi tên, không đổi ý nghĩa)."""
    x = str(x).strip()
    if x.startswith("DrDoS_"):
        x = x[len("DrDoS_"):]
    if x.lower() in ("udp-lag", "udplag"):
        x = "UDPLag"
    return x


def count_file(path: pathlib.Path) -> Counter:
    c = Counter()
    # Cột trong CSV gốc có thể là " Label" (có khoảng trắng), lọc theo strip()
    reader = pd.read_csv(
        path,
        usecols=lambda col: col.strip() == "Label",
        chunksize=CHUNK,
        dtype=str,
    )
    for chunk in reader:
        c.update(chunk.iloc[:, 0].str.strip().value_counts().to_dict())
    return c


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    files = sorted(RAW.rglob("*.csv"))
    
    print(f"Tìm thấy {len(files)} file CSV trong {RAW}\n")
    if not files:
        print("LỖI: Không tìm thấy file CSV nào! Kiểm tra lại đường dẫn data/raw/.")
        return

    for p in files:
        # Lấy tên nhóm dữ liệu (CSV-01-12 hoặc CSV-03-11)
        # Đường dẫn tương đối dạng: CSV-01-12/01-12/DrDoS_DNS.csv
        rel_parts = p.relative_to(RAW).parts
        day = rel_parts[0] if len(rel_parts) > 1 else p.parent.name

        t0 = time.time()
        counts = count_file(p)
        total = sum(counts.values())
        print(f"[{day}/{p.name}] {total:,} dòng, {time.time() - t0:.0f}s")
        
        for lab, n in counts.items():
            rows.append({
                "day": day,
                "file": p.name,
                "label_raw": lab,
                "label": norm_label(lab),
                "count": n,
            })

    df = pd.DataFrame(rows)
    df.to_csv(OUT_DIR / "label_counts_long.csv", index=False)

    # Bảng theo file x nhãn
    per_file = df.pivot_table(
        index=["day", "file"],
        columns="label_raw",
        values="count",
        aggfunc="sum",
        fill_value=0,
    )
    per_file.to_csv(OUT_DIR / "label_counts_per_file.csv")

    # Bảng tổng theo ngày x nhãn (đã chuẩn hóa tên)
    per_day = df.pivot_table(
        index="label",
        columns="day",
        values="count",
        aggfunc="sum",
        fill_value=0,
    )
    per_day["total"] = per_day.sum(axis=1)
    per_day.to_csv(OUT_DIR / "label_counts_per_day.csv")

    pd.set_option("display.width", 200, "display.max_columns", 50)
    print("\n=== TỔNG THEO NGÀY (nhãn đã chuẩn hóa) ===")
    print(per_day.sort_values("total", ascending=False).to_string())

    print("\n=== TỈ LỆ BENIGN THEO NGÀY ===")
    for day_name, g in df.groupby("day"):
        tot = g["count"].sum()
        ben = g.loc[g["label"] == "BENIGN", "count"].sum()
        print(f"{day_name}: BENIGN {ben:,} / {tot:,} = {ben / tot:.3%}")

    print("\n=== LABEL THỰC SỰ TRONG TỪNG FILE ===")
    print(per_file.to_string())
    print(f"\nĐã lưu 3 file CSV vào {OUT_DIR}/")


if __name__ == "__main__":
    main()