import datetime
import hashlib
import json
import pathlib

# Lấy thư mục gốc project (~/ddos-project)
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
MANIFEST_PATH = BASE_DIR / "data" / "MANIFEST.json"


def sha256(p, chunk=1 << 20):  # Đọc từng khối 1MB
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def main():
    csv_files = sorted(RAW_DIR.rglob("*.csv"))
    print(f"Tìm thấy {len(csv_files)} file CSV. Đang tính toán mã SHA-256...")

    file_entries = []
    for p in csv_files:
        # Lấy đường dẫn tương đối để phân biệt file trùng tên giữa các thư mục
        rel_path = str(p.relative_to(RAW_DIR))
        print(f" -> Đang xử lý: {rel_path} ({p.stat().st_size / (1024**2):.1f} MB)")

        file_entries.append(
            {
                "path": rel_path,  # Ví dụ: CSV-01-12/01-12/Syn.csv
                "name": p.name,  # Syn.csv
                "bytes": p.stat().st_size,
                "sha256": sha256(p),
            }
        )

    manifest = {
        "downloaded_on": str(datetime.date.today()),
        "source": "https://www.unb.ca/cic/datasets/ddos-2019.html",
        "files": file_entries,
    }

    # Đảm bảo tạo thư mục data/ nếu chưa có
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Ghi file
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"\n[Thành công] Đã ghi thông tin {len(file_entries)} file vào {MANIFEST_PATH}")


if __name__ == "__main__":
    main()