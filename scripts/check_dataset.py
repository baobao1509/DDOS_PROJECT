import pathlib
import pandas as pd

# Xác định thư mục gốc project (~/ddos-project)
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

tr_path = PROCESSED_DIR / "train.parquet"
te_path = PROCESSED_DIR / "test.parquet"

# Kiểm tra file tồn tại trước khi đọc
if not tr_path.exists() or not te_path.exists():
    raise FileNotFoundError(
        f"Không tìm thấy file Parquet trong {PROCESSED_DIR}. "
        "Hãy chạy 'python3 build_dataset.py' trước!"
    )

tr = pd.read_parquet(tr_path)
te = pd.read_parquet(te_path)

META = {"Timestamp", "label_raw", "src_file", "family", "y"}
feat = [c for c in tr.columns if c not in META]

print(f"train: {tr.shape}, test: {te.shape}")
print(f"Số feature: {len(feat)}")
print(f"Cột train == test: {list(tr.columns) == list(te.columns)}")

for name, df in (("train", tr), ("test", te)):
    print(f"\n=== {name} ===")
    print(f"BENIGN: {(df['y'] == 0).sum():,} ({(df['y'] == 0).mean():.1%})")
    print(f"NaN trong feature: {int(df[feat].isna().sum().sum())}")
    print(
        f"Cột hằng số (1 giá trị duy nhất): "
        f"{[c for c in feat if df[c].nunique() == 1]}"
    )
    print(df["family"].value_counts().to_string())

# Kiểm tra rò rỉ: dòng test có feature giống train không
h_tr = set(pd.util.hash_pandas_object(tr[feat], index=False))
h_te = pd.util.hash_pandas_object(te[feat], index=False)
print(f"\nDòng test trùng feature với train: {int(h_te.isin(h_tr).sum())} (phải = 0)")