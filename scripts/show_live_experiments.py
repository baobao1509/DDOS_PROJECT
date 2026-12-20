"""Hiển thị CSV measurement, chỉ đọc: python scripts/show_live_experiments.py."""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Xem kết quả live experiment dễ đọc")
    parser.add_argument("--all", action="store_true", help="Xem tất cả; mặc định xem lần mới nhất")
    args = parser.parse_args()
    path = ROOT / "results/live_experiments.csv"
    if not path.is_file():
        raise SystemExit(f"Chưa có file: {path}")
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        print("Chưa có first response được ghi. CSV hiện chỉ có header.")
        return
    for row in rows if args.all else rows[-1:]:
        # Tính từ integer ns gốc để giữ đúng định nghĩa; không sửa dữ liệu CSV.
        t0, t1, t2 = (int(row[f"t{i}_ns"]) for i in range(3))
        if not t0 <= t1 <= t2:
            raise ValueError(f"Timestamp không hợp lệ: {row['experiment_id']}")
        detection = (t1 - t0) / 1_000_000
        mitigation = (t2 - t1) / 1_000_000
        total = (t2 - t0) / 1_000_000
        print(f"\nEXPERIMENT: {row['experiment_id']}")
        print(f"Nguồn: {row['source_ip']} → port {row['target_port']}")
        print(f"First action: {row['first_action']} | Điểm nghi ngờ: {float(row['first_score']):.8g}")
        print()
        print(f"{'Chỉ số':<27} {'Thời gian':>14} {'Target':>14} {'Kết quả':>10}")
        print("-" * 68)
        for name, value, limit in (("Detection (T0 → T1)", detection, 5000),
                                   ("Mitigation (T1 → T2)", mitigation, 10000)):
            print(f"{name:<27} {value:>11.3f} ms {('≤ '+str(limit)+' ms'):>14} "
                  f"{('PASS' if value <= limit else 'FAIL'):>10}")
        print(f"{'Tổng phản ứng (T0 → T2)':<27} {total:>11.3f} ms {'—':>14} {'—':>10}")
        print(f"\nT0 ── {detection / 1000:.3f} s ──> T1 ── {mitigation:.3f} ms ──> T2")
        print("T0: bắt đầu workload; T1: first LIMIT/BLOCK; T2: nftables áp rule xong.")
    print("\nPASS/FAIL chỉ cho từng experiment; chưa chứng minh độ ổn định qua nhiều lần đo.")
    print("Score không phải calibrated probability; offline accuracy không đại diện cho partial-flow live.")


if __name__ == "__main__":
    main()
