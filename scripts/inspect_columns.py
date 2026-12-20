import argparse
import pathlib
import pandas as pd

# Xác định thư mục gốc project (~/ddos-project) dựa trên vị trí file script
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW = BASE_DIR / "data" / "raw"
OUT = BASE_DIR / "results" / "columns_report.txt"


def count_rows(path, chunk=1 << 24):
    # Đếm số dòng nhanh bằng cách đếm ký tự xuống dòng, trừ 1 dòng header
    n = 0
    with open(path, "rb") as f:
        while b := f.read(chunk):
            n += b.count(b"\n")
    return n - 1


def main(sample_rows, do_count):
    # Tự động tạo thư mục parent (results/) nếu chưa có
    OUT.parent.mkdir(parents=True, exist_ok=True)

    files = sorted(RAW.rglob("*.csv"))
    lines = [f"Tim thay {len(files)} file CSV trong {RAW}\n"]
    first_cols = None

    for p in files:
        # Lấy đường dẫn tương đối để hiển thị chính xác (vd: CSV-01-12/01-12/DrDoS_DNS.csv)
        rel_path = p.relative_to(RAW)

        df = pd.read_csv(p, nrows=sample_rows, low_memory=False)
        df.columns = df.columns.str.strip()  # Xóa khoảng trắng thừa ở tên cột
        cols = df.columns.tolist()

        lines.append("=" * 70)
        lines.append(f"File: {rel_path}  ({p.stat().st_size / 1e9:.2f} GB)")
        lines.append(f"So cot: {len(cols)}")
        
        if do_count:
            print(f"Đang đếm số dòng cho {p.name}...")
            lines.append(f"So dong: {count_rows(p):,}")
            
        if "Label" in df.columns:
            lines.append(
                f"Label (trong {len(df):,} dong dau): "
                f"{df['Label'].value_counts().to_dict()}"
            )
            
        if first_cols is None:
            first_cols = cols
            lines.append("Danh sach cot (file dau tien):")
            for i, c in enumerate(cols):
                lines.append(f"  {i:>2}. {c}  [{df[c].dtype}]")
        else:
            same = cols == first_cols
            lines.append(f"Cot giong file dau tien: {same}")
            if not same:
                lines.append(f"  Thieu: {sorted(set(first_cols) - set(cols))}")
                lines.append(f"  Thua : {sorted(set(cols) - set(first_cols))}")

    text = "\n".join(lines)
    OUT.write_text(text, encoding="utf-8")
    print(text)
    print(f"\nDa luu vao {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--rows",
        type=int,
        default=50000,
        help="so dong doc de lay mau moi file",
    )
    ap.add_argument(
        "--count",
        action="store_true",
        help="dem tong so dong (cham, ~vai phut)",
    )
    a = ap.parse_args()
    main(a.rows, a.count)