# DT023 — Dữ kiện từ repo

Phạm vi là workspace `/home/victus/ddos-project`. Nguồn là mã, tài liệu, metadata và artifact hiện có. Các checksum được chép từ manifest. Không có lượt train, replay, kiểm thử hoặc thực nghiệm mới. Dòng nguồn được đánh số từ 1. Các phép đếm và quy đổi trực tiếp được ghi rõ.

## 1. Cấu trúc repo đến độ sâu 3

Tree giữ tên các thư mục môi trường, metadata và bộ nhớ đệm, không bung nội dung các thư mục này. Những mục khác hiện theo trạng thái filesystem tại lúc kiểm kê.

```text
.
├── .agents/
├── .aws/
├── .codex/
├── .git/
├── .gitignore
├── .venv/
├── configs/
│   └── success_criteria.yaml
├── data/
│   ├── MANIFEST.json
│   ├── processed/
│   │   ├── test.parquet
│   │   └── train.parquet
│   └── raw/
│       ├── CSV-01-12/
│       └── CSV-03-11/
├── docker/
│   ├── attacker/
│   │   ├── __pycache__/
│   │   └── run_experiment.py
│   ├── client/
│   │   ├── __pycache__/
│   │   ├── run_calibration.py
│   │   └── run_normal.py
│   ├── detector/
│   │   ├── Dockerfile
│   │   ├── __pycache__/
│   │   ├── adaptive_thresholds.py
│   │   ├── controller.py
│   │   ├── csv_stream.py
│   │   ├── experiment_measurement.py
│   │   ├── lab_listener.py
│   │   ├── live_controller.py
│   │   ├── live_controller_rf.py
│   │   ├── live_predict.py
│   │   ├── proxy.py
│   │   └── report_view.py
│   └── victim/
├── docker-compose.yml
├── docs/
│   ├── live_adaptation.md
│   ├── live_experiments.md
│   ├── live_mlp.md
│   ├── multi_source_demo.md
│   ├── paper.odt
│   └── security_tests.md
├── presentation/
│   └── repo_facts.md
├── requirements.txt
├── results/
│   ├── baseline_config.json
│   ├── baseline_per_family.csv
│   ├── baseline_results.csv
│   ├── columns_report.txt
│   ├── eda_feature_auc.csv
│   ├── evaluation/
│   │   ├── integration/
│   │   ├── resources/
│   │   ├── security/
│   │   └── unit/
│   ├── label_counts_long.csv
│   ├── label_counts_per_day.csv
│   ├── label_counts_per_file.csv
│   ├── live_adapt/
│   │   ├── active.json
│   │   ├── attack_after_adapt.log
│   │   ├── calibration_client.log
│   │   ├── controller.lock
│   │   ├── controller.log
│   │   ├── history.jsonl
│   │   ├── labels/
│   │   ├── run_summary.json
│   │   ├── status.json
│   │   ├── validation_comparison.json
│   │   └── versions/
│   ├── live_experiments/
│   │   ├── active.json
│   │   ├── controller.log
│   │   ├── exp_00873729be284f19a7e29ba38f970aa3.marker.json
│   │   ├── exp_00873729be284f19a7e29ba38f970aa3.response.json
│   │   ├── exp_0411b1a52fed497e9d0a4851d4dc85f4.marker.json
│   │   ├── exp_0411b1a52fed497e9d0a4851d4dc85f4.response.json
│   │   ├── exp_0c126fc1486e48d18666f40ea16c7ea4.marker.json
│   │   ├── exp_0c126fc1486e48d18666f40ea16c7ea4.response.json
│   │   ├── exp_15a4f15afbb0491e90c5fe31f45f25c1.marker.json
│   │   ├── exp_15a4f15afbb0491e90c5fe31f45f25c1.response.json
│   │   ├── exp_1757974bb3004e849bee2c14eadd6756.marker.json
│   │   ├── exp_1757974bb3004e849bee2c14eadd6756.response.json
│   │   ├── exp_20404e9bc8644f95a25a208d0aabe54a.marker.json
│   │   ├── exp_20404e9bc8644f95a25a208d0aabe54a.observation.json
│   │   ├── exp_54384688bd3747a79c8015f01f1c2eb1.marker.json
│   │   ├── exp_54384688bd3747a79c8015f01f1c2eb1.response.json
│   │   ├── exp_5e18d6f35ee4401897ba6b4822a2c2df.marker.json
│   │   ├── exp_5e18d6f35ee4401897ba6b4822a2c2df.response.json
│   │   ├── exp_64099d78bc1b46e395eb1afe6ca49353.marker.json
│   │   ├── exp_64099d78bc1b46e395eb1afe6ca49353.response.json
│   │   ├── exp_76b092e1c5e245edbffaed1731beb465.marker.json
│   │   ├── exp_76b092e1c5e245edbffaed1731beb465.observation.json
│   │   ├── exp_7ee3006e807242049d7f8c1033202680.marker.json
│   │   ├── exp_7ee3006e807242049d7f8c1033202680.response.json
│   │   ├── exp_862ed8dc65ae48f0836e6d403a4f6636.marker.json
│   │   ├── exp_862ed8dc65ae48f0836e6d403a4f6636.response.json
│   │   ├── exp_c3411bb59810454cbf78564aaacefff0.marker.json
│   │   ├── exp_c3411bb59810454cbf78564aaacefff0.response.json
│   │   ├── exp_c978e525acfe48248ba94ea5a4b3780d.marker.json
│   │   ├── exp_c978e525acfe48248ba94ea5a4b3780d.response.json
│   │   ├── exp_ceaa0bb2b2874388ae03acc0fe2c5608.marker.json
│   │   ├── exp_ceaa0bb2b2874388ae03acc0fe2c5608.response.json
│   │   ├── exp_e817eea4d1ae488a8ce17db55447594b.marker.json
│   │   ├── exp_e817eea4d1ae488a8ce17db55447594b.response.json
│   │   ├── exp_fbf2b093afc54b3ea1f14f9172842385.marker.json
│   │   ├── exp_fbf2b093afc54b3ea1f14f9172842385.response.json
│   │   ├── generator.lock
│   │   ├── multi_source_attack.log
│   │   ├── multi_source_controller.log
│   │   └── multi_source_normal.log
│   ├── live_experiments.csv
│   ├── mlp_features.json
│   ├── mlp_history.csv
│   ├── mlp_model.keras
│   ├── mlp_results.json
│   ├── mlp_scaler.joblib
│   ├── mlp_v2_results.csv
│   ├── mlp_v2_summary.json
│   ├── multi_source_demo_summary.json
│   ├── preprocess_report.json
│   ├── rf_A_seed42.joblib
│   ├── rf_importance_A_seed42.csv
│   ├── rule_best.json
│   ├── stream_inspection.json
│   ├── stream_v2_events.csv
│   ├── stream_v2_summary.json
│   ├── streaming_benchmark.json
│   ├── variant_per_family.csv
│   ├── variant_results.csv
│   ├── variant_v2_per_family.csv
│   └── variant_v2_results.csv
├── scripts/
│   ├── __pycache__/
│   ├── baseline.py
│   ├── build_dataset.py
│   ├── check_dataset.py
│   ├── check_live_features.py
│   ├── check_raw_order.py
│   ├── count_labels.py
│   ├── diagnose.py
│   ├── eda_features.py
│   ├── inspect_columns.py
│   ├── inspect_raw_csv.py
│   ├── inspect_stream.py
│   ├── make_manifest.py
│   ├── mlp.py
│   ├── predict_live_flow.py
│   ├── run_integration_tests.py
│   ├── run_security_tests.py
│   ├── run_unit_tests.py
│   ├── show_ddos_summary.py
│   ├── show_live_experiments.py
│   ├── simulate_stream.py
│   ├── variant.py
│   ├── variant_v2.py
│   └── variant_v2_mlp.py
├── src/
├── tests/
│   ├── CompletedFlowExportCheck.java
│   ├── __pycache__/
│   ├── security/
│   │   ├── __pycache__/
│   │   ├── controller_fixture.py
│   │   ├── lab_agent.py
│   │   ├── suite_support.py
│   │   └── test_safety.py
│   ├── test_adaptive_thresholds.py
│   ├── test_csv_stream.py
│   ├── test_experiment_measurement.py
│   ├── test_experiment_workload.py
│   └── test_live_controller_mlp.py
└── tools/
    └── CICFlowMeter/
        ├── .git/
        ├── .gradle/
        ├── LICENSE.txt
        ├── README.md
        ├── ReadMe.txt
        ├── build/
        ├── build-live/
        ├── build.gradle
        ├── data/
        ├── gradle/
        ├── gradlew
        ├── gradlew.bat
        ├── jnetpcap/
        ├── live-build.gradle
        ├── logs/
        ├── pom.xml
        ├── settings.gradle
        └── src/
```

| Thư mục | Nội dung có trong repo | Nguồn |
|---|---|---|
| configs | Tiêu chí đánh giá, cách chia và nhóm đặc trưng | `configs/success_criteria.yaml` |
| data | Manifest, CSV gốc và Parquet sau tiền xử lý | `data/MANIFEST.json`, `scripts/build_dataset.py:9–13,144–160` |
| docker | Mã các vai trò container, proxy, detector và client lab | `docker-compose.yml`, `docker/` |
| docs | Tài liệu offline/live, adapt, đo thời gian, kiểm thử | `docs/` |
| results | Artifact model/scaler, kết quả offline/live, kiểm thử và log | `results/` |
| scripts | Tiền xử lý, train, đánh giá, báo cáo và runner kiểm thử | `scripts/` |
| tests | Test Python và kiểm tra Java cho flow export | `tests/` |
| tools | Bản CICFlowMeter dùng trong repo | `tools/CICFlowMeter/README.md` |
| src | Thư mục rỗng tại lúc đọc | `src/` |
| presentation | Tài liệu trích xuất này | `presentation/repo_facts.md` |

## 2. Dữ liệu

Ngày tải ghi trong manifest là `2026-10-02` (`data/MANIFEST.json:2`). Đường dẫn, kích thước và SHA-256 từng file nằm nguyên văn dưới đây. Giá trị checksum tính lại trong lượt này: **KHÔNG TÌM THẤY**.

### `data/MANIFEST.json`

Nguồn: `data/MANIFEST.json:1–114`.

````json
{
  "downloaded_on": "2026-10-02",
  "source": "https://www.unb.ca/cic/datasets/ddos-2019.html",
  "files": [
    {
      "path": "CSV-01-12/01-12/DrDoS_DNS.csv",
      "name": "DrDoS_DNS.csv",
      "bytes": 2133307948,
      "sha256": "eee1a2cf10be29129f00930e250236c237b97d2941e8cea766006db82047df83"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_LDAP.csv",
      "name": "DrDoS_LDAP.csv",
      "bytes": 917302277,
      "sha256": "fbc836bfb01d9eb5f5a2b4aae3428d7c17f449ede5466273249a9ce6095338b0"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_MSSQL.csv",
      "name": "DrDoS_MSSQL.csv",
      "bytes": 1889181756,
      "sha256": "534ebd8bb98a571b6e0a65a65091cb22b09156fa4db82e5752a92df02ea5402b"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_NTP.csv",
      "name": "DrDoS_NTP.csv",
      "bytes": 645008606,
      "sha256": "b4ae33b2a22975f2c4c8b0e2bfc501fee38dae274dca37d4b01010de059c9c2c"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_NetBIOS.csv",
      "name": "DrDoS_NetBIOS.csv",
      "bytes": 1697479829,
      "sha256": "b0dbf6d712a021380cade45f753531a5860d0bfd4d338b4013ea5566d968329e"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_SNMP.csv",
      "name": "DrDoS_SNMP.csv",
      "bytes": 2172579815,
      "sha256": "a74a411a37fbb1a4d4acd20bb8a7e93714992e34d9fb08b3b2c5e1795c867eb7"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_SSDP.csv",
      "name": "DrDoS_SSDP.csv",
      "bytes": 1252686219,
      "sha256": "0bc1a2bb6dbef3851b7a2177ef74bd801dcf592b69ef5bbe5044821e695423c1"
    },
    {
      "path": "CSV-01-12/01-12/DrDoS_UDP.csv",
      "name": "DrDoS_UDP.csv",
      "bytes": 1506039371,
      "sha256": "85c54bf54f987586e1d8da14b76d1167baa4636755cae24e648067e5242d679a"
    },
    {
      "path": "CSV-01-12/01-12/Syn.csv",
      "name": "Syn.csv",
      "bytes": 637312127,
      "sha256": "05a272a7005be14262d3929ad16877db42fc74a03032a3a5b58d0230ab08896a"
    },
    {
      "path": "CSV-01-12/01-12/TFTP.csv",
      "name": "TFTP.csv",
      "bytes": 9302011115,
      "sha256": "b56314cca3f68c9027e9fa684c7c565df6fc5c510c87f12b1c00390364e44d7c"
    },
    {
      "path": "CSV-01-12/01-12/UDPLag.csv",
      "name": "UDPLag.csv",
      "bytes": 157968770,
      "sha256": "f67708a8462509932759ffed7eb92dca0f423267609d1be38a461708d4ea5b7e"
    },
    {
      "path": "CSV-03-11/03-11/LDAP.csv",
      "name": "LDAP.csv",
      "bytes": 871398918,
      "sha256": "d1cfc7cb9252b73d9789f7307d7583be9c3a8e90ee9c096eefe8b0d3d8be23c3"
    },
    {
      "path": "CSV-03-11/03-11/MSSQL.csv",
      "name": "MSSQL.csv",
      "bytes": 2386225228,
      "sha256": "d13cf30e7b987f7e916c54643f2e03dd4c31fc4b2051be175d5ee83d392d8f88"
    },
    {
      "path": "CSV-03-11/03-11/NetBIOS.csv",
      "name": "NetBIOS.csv",
      "bytes": 1418468105,
      "sha256": "ddd2e8cd76c125e1d93094af519845e2ed1eaf44edcd3f783b3a9dee638a5e1e"
    },
    {
      "path": "CSV-03-11/03-11/Portmap.csv",
      "name": "Portmap.csv",
      "bytes": 78611080,
      "sha256": "d0148da21f3c645b32b21b59386721eddd497a16e3de4e2950391e575fca2e28"
    },
    {
      "path": "CSV-03-11/03-11/Syn.csv",
      "name": "Syn.csv",
      "bytes": 1877372065,
      "sha256": "603648e7c56e9232b6d647470dc01b6451502c594a4ebf235b45103edb5e545a"
    },
    {
      "path": "CSV-03-11/03-11/UDP.csv",
      "name": "UDP.csv",
      "bytes": 1792797298,
      "sha256": "27e262e851f12a5fc29cd433fec53a63e9e8fc3cfdc1a1d78f77995bd175a59b"
    },
    {
      "path": "CSV-03-11/03-11/UDPLag.csv",
      "name": "UDPLag.csv",
      "bytes": 319793413,
      "sha256": "c8a471f56721118dc0c5ae86ae348cd261f81cf7313c08f5bbdf913005ce7ced"
    }
  ]
}
````

### `results/preprocess_report.json`

Nguồn: `results/preprocess_report.json:1–131`.

````json
{
  "seed": 42,
  "cap_per_family_per_day": 30000,
  "n_features": 80,
  "features": [
    "Source Port",
    "Destination Port",
    "Protocol",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Fwd Packet Length Max",
    "Fwd Packet Length Min",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Bwd Packet Length Max",
    "Bwd Packet Length Min",
    "Bwd Packet Length Mean",
    "Bwd Packet Length Std",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Total",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Fwd IAT Min",
    "Bwd IAT Total",
    "Bwd IAT Mean",
    "Bwd IAT Std",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Fwd PSH Flags",
    "Bwd PSH Flags",
    "Fwd URG Flags",
    "Bwd URG Flags",
    "Fwd Header Length",
    "Bwd Header Length",
    "Fwd Packets/s",
    "Bwd Packets/s",
    "Min Packet Length",
    "Max Packet Length",
    "Packet Length Mean",
    "Packet Length Std",
    "Packet Length Variance",
    "FIN Flag Count",
    "SYN Flag Count",
    "RST Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "URG Flag Count",
    "CWE Flag Count",
    "ECE Flag Count",
    "Down/Up Ratio",
    "Average Packet Size",
    "Avg Fwd Segment Size",
    "Avg Bwd Segment Size",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
    "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets",
    "Subflow Fwd Bytes",
    "Subflow Bwd Packets",
    "Subflow Bwd Bytes",
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "act_data_pkt_fwd",
    "min_seg_size_forward",
    "Active Mean",
    "Active Std",
    "Active Max",
    "Active Min",
    "Idle Mean",
    "Idle Std",
    "Idle Max",
    "Idle Min",
    "Inbound"
  ],
  "stats": {
    "train": {
      "sampled": 386927,
      "dropped_nan_inf": 12311,
      "conflicting_label_hashes": 0,
      "dropped_duplicates": 874,
      "final_rows": 373742,
      "benign_ratio": 0.1487,
      "by_family": {
        "BENIGN": 55594,
        "SNMP": 29914,
        "NTP": 29532,
        "TFTP": 29508,
        "UDP": 29492,
        "LDAP": 29430,
        "SSDP": 29407,
        "MSSQL": 29318,
        "DNS": 29055,
        "NetBIOS": 28919,
        "UDPLag": 26908,
        "Syn": 26226,
        "WebDDoS": 439
      }
    },
    "test": {
      "sampled": 239246,
      "dropped_nan_inf": 8006,
      "conflicting_label_hashes": 0,
      "dropped_duplicates": 4735,
      "removed_leak_from_train": 126,
      "final_rows": 226379,
      "benign_ratio": 0.2281,
      "by_family": {
        "BENIGN": 51630,
        "LDAP": 29277,
        "UDP": 29226,
        "NetBIOS": 29010,
        "MSSQL": 28773,
        "Portmap": 28443,
        "Syn": 28147,
        "UDPLag": 1873
      }
    }
  }
}
````

- **train**: tổng 373742, BENIGN 55594, ATTACK 318148 (tổng trừ BENIGN); phân bố đầy đủ theo họ ở `results/preprocess_report.json:88–109`. Footer `data/processed/train.parquet` ghi 373742 dòng và 85 cột.

- **test**: tổng 226379, BENIGN 51630, ATTACK 174749 (tổng trừ BENIGN); phân bố đầy đủ theo họ ở `results/preprocess_report.json:111–128`. Footer `data/processed/test.parquet` ghi 226379 dòng và 85 cột.

Schema theo metadata Parquet. Danh sách cột và kiểu Arrow trùng giữa train/test. Nguồn: `data/processed/{train,test}.parquet` (metadata nhị phân).

```text
Source Port: float
Destination Port: float
Protocol: float
Timestamp: large_string
Flow Duration: float
Total Fwd Packets: float
Total Backward Packets: float
Total Length of Fwd Packets: float
Total Length of Bwd Packets: float
Fwd Packet Length Max: float
Fwd Packet Length Min: float
Fwd Packet Length Mean: float
Fwd Packet Length Std: float
Bwd Packet Length Max: float
Bwd Packet Length Min: float
Bwd Packet Length Mean: float
Bwd Packet Length Std: float
Flow Bytes/s: float
Flow Packets/s: float
Flow IAT Mean: float
Flow IAT Std: float
Flow IAT Max: float
Flow IAT Min: float
Fwd IAT Total: float
Fwd IAT Mean: float
Fwd IAT Std: float
Fwd IAT Max: float
Fwd IAT Min: float
Bwd IAT Total: float
Bwd IAT Mean: float
Bwd IAT Std: float
Bwd IAT Max: float
Bwd IAT Min: float
Fwd PSH Flags: float
Bwd PSH Flags: float
Fwd URG Flags: float
Bwd URG Flags: float
Fwd Header Length: float
Bwd Header Length: float
Fwd Packets/s: float
Bwd Packets/s: float
Min Packet Length: float
Max Packet Length: float
Packet Length Mean: float
Packet Length Std: float
Packet Length Variance: float
FIN Flag Count: float
SYN Flag Count: float
RST Flag Count: float
PSH Flag Count: float
ACK Flag Count: float
URG Flag Count: float
CWE Flag Count: float
ECE Flag Count: float
Down/Up Ratio: float
Average Packet Size: float
Avg Fwd Segment Size: float
Avg Bwd Segment Size: float
Fwd Avg Bytes/Bulk: float
Fwd Avg Packets/Bulk: float
Fwd Avg Bulk Rate: float
Bwd Avg Bytes/Bulk: float
Bwd Avg Packets/Bulk: float
Bwd Avg Bulk Rate: float
Subflow Fwd Packets: float
Subflow Fwd Bytes: float
Subflow Bwd Packets: float
Subflow Bwd Bytes: float
Init_Win_bytes_forward: float
Init_Win_bytes_backward: float
act_data_pkt_fwd: float
min_seg_size_forward: float
Active Mean: float
Active Std: float
Active Max: float
Active Min: float
Idle Mean: float
Idle Std: float
Idle Max: float
Idle Min: float
Inbound: float
label_raw: large_string
src_file: large_string
family: large_string
y: int8
```

Schema/kiểm tra cột đầu vào CSV được lưu tại `results/columns_report.txt`. Thống kê nhãn gốc theo file/ngày có ở `results/label_counts_long.csv`, `results/label_counts_per_file.csv`, `results/label_counts_per_day.csv`. Phân bố sau tiền xử lý dùng `by_family` trong báo cáo trên.

### Schema CSV gốc theo báo cáo khám phá dữ liệu

Trích `results/columns_report.txt:4–95`. Kiểu cột được báo cáo ở file CSV đầu tiên.

```text
File: CSV-01-12/01-12/DrDoS_DNS.csv  (2.13 GB)
So cot: 88
Label (trong 50,000 dong dau): {'DrDoS_DNS': 48298, 'BENIGN': 1702}
Danh sach cot (file dau tien):
   0. Unnamed: 0  [int64]
   1. Flow ID  [str]
   2. Source IP  [str]
   3. Source Port  [int64]
   4. Destination IP  [str]
   5. Destination Port  [int64]
   6. Protocol  [int64]
   7. Timestamp  [str]
   8. Flow Duration  [int64]
   9. Total Fwd Packets  [int64]
  10. Total Backward Packets  [int64]
  11. Total Length of Fwd Packets  [float64]
  12. Total Length of Bwd Packets  [float64]
  13. Fwd Packet Length Max  [float64]
  14. Fwd Packet Length Min  [float64]
  15. Fwd Packet Length Mean  [float64]
  16. Fwd Packet Length Std  [float64]
  17. Bwd Packet Length Max  [float64]
  18. Bwd Packet Length Min  [float64]
  19. Bwd Packet Length Mean  [float64]
  20. Bwd Packet Length Std  [float64]
  21. Flow Bytes/s  [float64]
  22. Flow Packets/s  [float64]
  23. Flow IAT Mean  [float64]
  24. Flow IAT Std  [float64]
  25. Flow IAT Max  [float64]
  26. Flow IAT Min  [float64]
  27. Fwd IAT Total  [float64]
  28. Fwd IAT Mean  [float64]
  29. Fwd IAT Std  [float64]
  30. Fwd IAT Max  [float64]
  31. Fwd IAT Min  [float64]
  32. Bwd IAT Total  [float64]
  33. Bwd IAT Mean  [float64]
  34. Bwd IAT Std  [float64]
  35. Bwd IAT Max  [float64]
  36. Bwd IAT Min  [float64]
  37. Fwd PSH Flags  [int64]
  38. Bwd PSH Flags  [int64]
  39. Fwd URG Flags  [int64]
  40. Bwd URG Flags  [int64]
  41. Fwd Header Length  [int64]
  42. Bwd Header Length  [int64]
  43. Fwd Packets/s  [float64]
  44. Bwd Packets/s  [float64]
  45. Min Packet Length  [float64]
  46. Max Packet Length  [float64]
  47. Packet Length Mean  [float64]
  48. Packet Length Std  [float64]
  49. Packet Length Variance  [float64]
  50. FIN Flag Count  [int64]
  51. SYN Flag Count  [int64]
  52. RST Flag Count  [int64]
  53. PSH Flag Count  [int64]
  54. ACK Flag Count  [int64]
  55. URG Flag Count  [int64]
  56. CWE Flag Count  [int64]
  57. ECE Flag Count  [int64]
  58. Down/Up Ratio  [float64]
  59. Average Packet Size  [float64]
  60. Avg Fwd Segment Size  [float64]
  61. Avg Bwd Segment Size  [float64]
  62. Fwd Header Length.1  [int64]
  63. Fwd Avg Bytes/Bulk  [int64]
  64. Fwd Avg Packets/Bulk  [int64]
  65. Fwd Avg Bulk Rate  [int64]
  66. Bwd Avg Bytes/Bulk  [int64]
  67. Bwd Avg Packets/Bulk  [int64]
  68. Bwd Avg Bulk Rate  [int64]
  69. Subflow Fwd Packets  [int64]
  70. Subflow Fwd Bytes  [int64]
  71. Subflow Bwd Packets  [int64]
  72. Subflow Bwd Bytes  [int64]
  73. Init_Win_bytes_forward  [int64]
  74. Init_Win_bytes_backward  [int64]
  75. act_data_pkt_fwd  [int64]
  76. min_seg_size_forward  [int64]
  77. Active Mean  [float64]
  78. Active Std  [float64]
  79. Active Max  [float64]
  80. Active Min  [float64]
  81. Idle Mean  [float64]
  82. Idle Std  [float64]
  83. Idle Max  [float64]
  84. Idle Min  [float64]
  85. SimillarHTTP  [str]
  86. Inbound  [int64]
  87. Label  [str]
```

## 3. Tiền xử lý và ranh giới train/test

1. Quét CSV đã sắp xếp dưới `data/raw`. Gán theo token đường dẫn `01-12` → train, `03-11` → test. Dùng `label_counts_long.csv` dựng xác suất lấy mẫu theo split và nhãn gốc. BENIGN có xác suất 1, nhãn còn lại dùng `min(1, cap/count)`. CLI mặc định cap 30000 và seed 42; giá trị lượt đã lưu ở đầu `results/preprocess_report.json`. Nguồn: `scripts/build_dataset.py:28–65,170–175`.
2. Đọc chunk 500000, bỏ `Unnamed: 0`, `Flow ID`, `Source IP`, `Destination IP`, `Fwd Header Length.1`, `SimillarHTTP`; strip tên cột và nhãn; lấy mẫu ngẫu nhiên; ép các cột đặc trưng sang số với `errors="coerce"`; giữ tên file nguồn. Nguồn: `scripts/build_dataset.py:15–25,70–93`.
3. Đổi `Label` thành `label_raw`, bỏ tiền tố `DrDoS_`, chuẩn hóa `udp-lag`/`udplag` thành `UDPLag`. `y=0` cho BENIGN, `y=1` cho phần còn lại. Đổi ±Inf thành NaN và loại dòng có NaN ở bất kỳ feature nào. Cast float32. Hash trên toàn bộ cột feature ở bước tiền xử lý, đếm hash có nhiều nhãn nhị phân, giữ một dòng đầu tiên mỗi hash trong từng split. Lọc khỏi test các hash đã có trong train, rồi bỏ cột hash khi xuất Parquet. Nguồn: `scripts/build_dataset.py:37–43,97–149`.
4. MLP suy ra cột hằng từ train, bỏ metadata và Source Port, Destination Port, Inbound. Cấu hình ghi mục tiêu là bộ hành vi và đối chứng bằng ablation, quyết định dựa trên EDA train trước khi xem kết quả test. Lý do định lượng riêng cho từng cột port/Inbound: **KHÔNG TÌM THẤY** trong cấu hình. Nguồn: `configs/success_criteria.yaml`, `scripts/mlp.py:24–60`, `results/baseline_config.json`.
5. `StandardScaler.fit_transform` chạy trên toàn bộ X_train trước khi Keras tách validation; transform test bằng scaler đó. Validation là 20% cuối train trước shuffle. Class weights chỉ tính trên phần fit (80% đầu). Nguồn: `scripts/mlp.py:20–21,126–167`.
6. Các chỗ chạm test được ghi nhận: build đọc/làm sạch/test và lọc hash trùng train; MLP kiểm tra metadata, cột, giá trị và transform test rồi predict để chấm kết quả; V2 dùng phần BENIGN đến sớm trong test để hiệu chỉnh và phần BENIGN còn lại cộng toàn bộ ATTACK để đánh giá. Không có thao tác fit scaler/MLP trên test trong `mlp.py`. Nguồn: `scripts/build_dataset.py:130–149`, `scripts/mlp.py:36–53,63–83,103–117,129–172`, `scripts/variant_v2_mlp.py:28–87,143–178,193–211`.

Danh sách đầy đủ A_behavior theo thứ tự model:

### `results/mlp_features.json`

Nguồn: `results/mlp_features.json:1–67`.

````json
[
  "Protocol",
  "Flow Duration",
  "Total Fwd Packets",
  "Total Backward Packets",
  "Total Length of Fwd Packets",
  "Total Length of Bwd Packets",
  "Fwd Packet Length Max",
  "Fwd Packet Length Min",
  "Fwd Packet Length Mean",
  "Fwd Packet Length Std",
  "Bwd Packet Length Max",
  "Bwd Packet Length Min",
  "Bwd Packet Length Mean",
  "Bwd Packet Length Std",
  "Flow Bytes/s",
  "Flow Packets/s",
  "Flow IAT Mean",
  "Flow IAT Std",
  "Flow IAT Max",
  "Flow IAT Min",
  "Fwd IAT Total",
  "Fwd IAT Mean",
  "Fwd IAT Std",
  "Fwd IAT Max",
  "Fwd IAT Min",
  "Bwd IAT Total",
  "Bwd IAT Mean",
  "Bwd IAT Std",
  "Bwd IAT Max",
  "Bwd IAT Min",
  "Fwd PSH Flags",
  "Fwd Header Length",
  "Bwd Header Length",
  "Fwd Packets/s",
  "Bwd Packets/s",
  "Min Packet Length",
  "Max Packet Length",
  "Packet Length Mean",
  "Packet Length Std",
  "Packet Length Variance",
  "SYN Flag Count",
  "RST Flag Count",
  "ACK Flag Count",
  "URG Flag Count",
  "CWE Flag Count",
  "Down/Up Ratio",
  "Average Packet Size",
  "Avg Fwd Segment Size",
  "Avg Bwd Segment Size",
  "Subflow Fwd Packets",
  "Subflow Fwd Bytes",
  "Subflow Bwd Packets",
  "Subflow Bwd Bytes",
  "Init_Win_bytes_forward",
  "Init_Win_bytes_backward",
  "act_data_pkt_fwd",
  "min_seg_size_forward",
  "Active Mean",
  "Active Std",
  "Active Max",
  "Active Min",
  "Idle Mean",
  "Idle Std",
  "Idle Max",
  "Idle Min"
]
````

## 4. MLP

- Kiến trúc: Input(65) → Dense(128, ReLU) → Dropout(0.2) → Dense(64, ReLU) → Dropout(0.2) → Dense(32, ReLU) → Dense(1, sigmoid). Compile với Adam và binary_crossentropy. Nguồn: `scripts/mlp.py:147–158`.
- Learning rate không truyền tường minh trong script. Cấu hình optimizer đã lưu ghi `0.0010000000474974513`. Nguồn: `results/mlp_model.keras!config.json`, trường `compile_config.optimizer.config.learning_rate`.
- Fit tối đa 50 epoch, batch 1024, shuffle bật, early stopping theo val_loss với patience 5 và restore_best_weights. Seed 42 cho NumPy và Keras. Nguồn: `scripts/mlp.py:20,126–127,159–171`.
- Artifact ghi các class weight, số epoch thực chạy, epoch tốt nhất, thời gian fit và phiên bản TensorFlow. Chép nguyên văn ở mục 10. Lịch sử loss/val_loss mỗi epoch dưới đây.

### `results/mlp_history.csv`

Nguồn: `results/mlp_history.csv:1–16`.

````csv
epoch_index,loss,val_loss
0,0.09330416470766068,0.11906291544437408
1,0.01800072193145752,0.09694203734397888
2,0.015087077394127846,0.08773213624954224
3,0.01353811752051115,0.07423527538776398
4,0.01298168208450079,0.07653335481882095
5,0.011624462902545929,0.0752202495932579
6,0.010097630321979523,0.07311145961284637
7,0.00839188601821661,0.06906583160161972
8,0.007439561188220978,0.07063715159893036
9,0.006646953988820314,0.05801815167069435
10,0.005634179338812828,0.05890936404466629
11,0.006375238299369812,0.06140042096376419
12,0.0058680870570242405,0.06895537674427032
13,0.0051284609362483025,0.0637798085808754
14,0.004785987548530102,0.07834449410438538
````

## 5. Baseline, RF và ablation

- Rule baseline: dùng Flow Packets/s, lấy phân vị trên điểm BENIGN train với FPR mục tiêu 0.01, áp dấu và ngưỡng theo `scripts/baseline.py:20,54–68`. `rule_best.json` ghi rule khác theo Fwd Packet Length Min; giữ riêng hai artifact.
- RF: `n_estimators=100`, `n_jobs=-1`, `class_weight="balanced_subsample"`, seed 42/43/44 truyền qua random_state. A_behavior gồm 65 feature, B thêm Source Port/Destination Port, C thêm Inbound. Nguồn: `scripts/baseline.py:15–33,70–81`, `results/baseline_config.json`.
- RF variant dùng Set A, cùng cấu hình RF, GroupKFold 5 fold theo src_file để chọn ngưỡng từ xác suất out-of-fold train; fit RF cuối trên train. So sánh ngưỡng đơn `p >= 0.5` với ngưỡng P95/P99 BENIGN out-of-fold. Nguồn: `scripts/variant.py:10–44`. RF v2 dùng cùng tham số RF, seed 42/43/44, các tỷ lệ 0.02/0.05/0.10, mục tiêu calibration 0.01/0.05. Nguồn: `scripts/variant_v2.py:112–129,227–300`. Các bảng dưới đây giữ nguyên số và precision của file.

### `results/baseline_config.json`

Nguồn: `results/baseline_config.json:1–240`.

````json
{
  "seeds": [
    42,
    43,
    44
  ],
  "rf_params": {
    "n_estimators": 100,
    "n_jobs": -1,
    "class_weight": "balanced_subsample"
  },
  "rule": {
    "feature": "Flow Packets/s",
    "target_fpr_on_train": 0.01,
    "sign": 1.0,
    "threshold": 2000000.0
  },
  "constant_columns_dropped": [
    "Bwd PSH Flags",
    "Fwd URG Flags",
    "Bwd URG Flags",
    "FIN Flag Count",
    "PSH Flag Count",
    "ECE Flag Count",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
    "Bwd Avg Bulk Rate"
  ],
  "feature_sets": {
    "A_behavior": [
      "Protocol",
      "Flow Duration",
      "Total Fwd Packets",
      "Total Backward Packets",
      "Total Length of Fwd Packets",
      "Total Length of Bwd Packets",
      "Fwd Packet Length Max",
      "Fwd Packet Length Min",
      "Fwd Packet Length Mean",
      "Fwd Packet Length Std",
      "Bwd Packet Length Max",
      "Bwd Packet Length Min",
      "Bwd Packet Length Mean",
      "Bwd Packet Length Std",
      "Flow Bytes/s",
      "Flow Packets/s",
      "Flow IAT Mean",
      "Flow IAT Std",
      "Flow IAT Max",
      "Flow IAT Min",
      "Fwd IAT Total",
      "Fwd IAT Mean",
      "Fwd IAT Std",
      "Fwd IAT Max",
      "Fwd IAT Min",
      "Bwd IAT Total",
      "Bwd IAT Mean",
      "Bwd IAT Std",
      "Bwd IAT Max",
      "Bwd IAT Min",
      "Fwd PSH Flags",
      "Fwd Header Length",
      "Bwd Header Length",
      "Fwd Packets/s",
      "Bwd Packets/s",
      "Min Packet Length",
      "Max Packet Length",
      "Packet Length Mean",
      "Packet Length Std",
      "Packet Length Variance",
      "SYN Flag Count",
      "RST Flag Count",
      "ACK Flag Count",
      "URG Flag Count",
      "CWE Flag Count",
      "Down/Up Ratio",
      "Average Packet Size",
      "Avg Fwd Segment Size",
      "Avg Bwd Segment Size",
      "Subflow Fwd Packets",
      "Subflow Fwd Bytes",
      "Subflow Bwd Packets",
      "Subflow Bwd Bytes",
      "Init_Win_bytes_forward",
      "Init_Win_bytes_backward",
      "act_data_pkt_fwd",
      "min_seg_size_forward",
      "Active Mean",
      "Active Std",
      "Active Max",
      "Active Min",
      "Idle Mean",
      "Idle Std",
      "Idle Max",
      "Idle Min"
    ],
    "B_plus_ports": [
      "Protocol",
      "Flow Duration",
      "Total Fwd Packets",
      "Total Backward Packets",
      "Total Length of Fwd Packets",
      "Total Length of Bwd Packets",
      "Fwd Packet Length Max",
      "Fwd Packet Length Min",
      "Fwd Packet Length Mean",
      "Fwd Packet Length Std",
      "Bwd Packet Length Max",
      "Bwd Packet Length Min",
      "Bwd Packet Length Mean",
      "Bwd Packet Length Std",
      "Flow Bytes/s",
      "Flow Packets/s",
      "Flow IAT Mean",
      "Flow IAT Std",
      "Flow IAT Max",
      "Flow IAT Min",
      "Fwd IAT Total",
      "Fwd IAT Mean",
      "Fwd IAT Std",
      "Fwd IAT Max",
      "Fwd IAT Min",
      "Bwd IAT Total",
      "Bwd IAT Mean",
      "Bwd IAT Std",
      "Bwd IAT Max",
      "Bwd IAT Min",
      "Fwd PSH Flags",
      "Fwd Header Length",
      "Bwd Header Length",
      "Fwd Packets/s",
      "Bwd Packets/s",
      "Min Packet Length",
      "Max Packet Length",
      "Packet Length Mean",
      "Packet Length Std",
      "Packet Length Variance",
      "SYN Flag Count",
      "RST Flag Count",
      "ACK Flag Count",
      "URG Flag Count",
      "CWE Flag Count",
      "Down/Up Ratio",
      "Average Packet Size",
      "Avg Fwd Segment Size",
      "Avg Bwd Segment Size",
      "Subflow Fwd Packets",
      "Subflow Fwd Bytes",
      "Subflow Bwd Packets",
      "Subflow Bwd Bytes",
      "Init_Win_bytes_forward",
      "Init_Win_bytes_backward",
      "act_data_pkt_fwd",
      "min_seg_size_forward",
      "Active Mean",
      "Active Std",
      "Active Max",
      "Active Min",
      "Idle Mean",
      "Idle Std",
      "Idle Max",
      "Idle Min",
      "Source Port",
      "Destination Port"
    ],
    "C_plus_ports_inbound": [
      "Protocol",
      "Flow Duration",
      "Total Fwd Packets",
      "Total Backward Packets",
      "Total Length of Fwd Packets",
      "Total Length of Bwd Packets",
      "Fwd Packet Length Max",
      "Fwd Packet Length Min",
      "Fwd Packet Length Mean",
      "Fwd Packet Length Std",
      "Bwd Packet Length Max",
      "Bwd Packet Length Min",
      "Bwd Packet Length Mean",
      "Bwd Packet Length Std",
      "Flow Bytes/s",
      "Flow Packets/s",
      "Flow IAT Mean",
      "Flow IAT Std",
      "Flow IAT Max",
      "Flow IAT Min",
      "Fwd IAT Total",
      "Fwd IAT Mean",
      "Fwd IAT Std",
      "Fwd IAT Max",
      "Fwd IAT Min",
      "Bwd IAT Total",
      "Bwd IAT Mean",
      "Bwd IAT Std",
      "Bwd IAT Max",
      "Bwd IAT Min",
      "Fwd PSH Flags",
      "Fwd Header Length",
      "Bwd Header Length",
      "Fwd Packets/s",
      "Bwd Packets/s",
      "Min Packet Length",
      "Max Packet Length",
      "Packet Length Mean",
      "Packet Length Std",
      "Packet Length Variance",
      "SYN Flag Count",
      "RST Flag Count",
      "ACK Flag Count",
      "URG Flag Count",
      "CWE Flag Count",
      "Down/Up Ratio",
      "Average Packet Size",
      "Avg Fwd Segment Size",
      "Avg Bwd Segment Size",
      "Subflow Fwd Packets",
      "Subflow Fwd Bytes",
      "Subflow Bwd Packets",
      "Subflow Bwd Bytes",
      "Init_Win_bytes_forward",
      "Init_Win_bytes_backward",
      "act_data_pkt_fwd",
      "min_seg_size_forward",
      "Active Mean",
      "Active Std",
      "Active Max",
      "Active Min",
      "Idle Mean",
      "Idle Std",
      "Idle Max",
      "Idle Min",
      "Source Port",
      "Destination Port",
      "Inbound"
    ]
  }
}
````

### `results/rule_best.json`

Nguồn: `results/rule_best.json:1–8`.

````json
{
  "feature": "Fwd Packet Length Min",
  "sign": 1.0,
  "threshold": 83.0,
  "train_recall": 0.8339986421413933,
  "test_fbr": 0.00747627348440829,
  "test_recall": 0.8375326897435751
}
````

### `results/baseline_results.csv`

Nguồn: `results/baseline_results.csv:1–11`.

````csv
model,feature_set,n_features,seed,fit_s,predict_s,us_per_flow,precision,recall,f1,pr_auc,roc_auc,false_block_rate
Rule(Flow Packets/s),-,1,-,0.0,0.00017154499994376238,0.0007577778855095321,0.0,0.0,0.0,0.9358104011588155,0.8395094943331172,0.0018981212473368197
RandomForest,A_behavior,65,42,5.74669449999999,0.20780178200004684,0.9179375383761164,0.9917726252804787,0.9940314393787661,0.9929007476507306,0.9992416309193202,0.9978070733048757,0.027910129769513847
RandomForest,A_behavior,65,43,5.385691854000015,0.17709212599993407,0.7822815985578789,0.9931823632190209,0.9953705028354954,0.9942752291480295,0.9992419521461691,0.9977653887144076,0.023126089482858804
RandomForest,A_behavior,65,44,5.464593609000076,0.19719425400001,0.871080153194466,0.9929229277750848,0.9963662166879352,0.9946415922125997,0.9993810639808751,0.9982225138015306,0.024036412938214218
RandomForest,B_plus_ports,67,42,5.834171649000041,0.22159963700005392,0.9788877811106769,0.99637207869623,0.9995536455144235,0.9979603263477843,0.9998231652004368,0.9994577770689852,0.01231841952353283
RandomForest,B_plus_ports,67,43,5.4869144010000355,0.2136048979999714,0.9435720539448067,0.9956457808528343,0.9997081528363538,0.9976728315215684,0.9998699773328282,0.9996086161429641,0.014797598295564594
RandomForest,B_plus_ports,67,44,5.505815294999934,0.2032701000000543,0.8979194183208439,0.9967126102217276,0.9993705257254691,0.9980397983792618,0.9998785548272682,0.9996302446852947,0.01115630447414294
RandomForest,C_plus_ports_inbound,68,42,5.338260934999994,0.17959537299998374,0.7933393689343258,0.9983601030792351,0.9998569376648794,0.9991079597438244,0.9999892833779179,0.9999661612550073,0.0055587836529149715
RandomForest,C_plus_ports_inbound,68,43,5.2652297610000005,0.18754693400001088,0.8284643628605607,0.9986739598872866,0.9998626601582842,0.9992679565120416,0.9999993243536529,0.9999978898374844,0.004493511524307573
RandomForest,C_plus_ports_inbound,68,44,5.41868526799999,0.20488787499994032,0.9050657304782702,0.9986054752243242,0.999868382651689,0.9992365298997195,0.9999984900905659,0.9999952919939501,0.004725934534185551
````

### `results/baseline_per_family.csv`

Nguồn: `results/baseline_per_family.csv:1–81`.

````csv
model,feature_set,seed,family,flagged_rate
Rule(Flow Packets/s),-,-,BENIGN,0.0018981212473368197
Rule(Flow Packets/s),-,-,LDAP,0.0
Rule(Flow Packets/s),-,-,MSSQL,0.0
Rule(Flow Packets/s),-,-,NetBIOS,0.0
Rule(Flow Packets/s),-,-,Portmap,0.0
Rule(Flow Packets/s),-,-,Syn,0.0
Rule(Flow Packets/s),-,-,UDP,0.0
Rule(Flow Packets/s),-,-,UDPLag,0.0
RandomForest,A_behavior,42,BENIGN,0.027910129769513847
RandomForest,A_behavior,42,LDAP,0.9999316869897872
RandomForest,A_behavior,42,MSSQL,0.9999304903902965
RandomForest,A_behavior,42,NetBIOS,0.9998965873836608
RandomForest,A_behavior,42,Portmap,0.9986991526913476
RandomForest,A_behavior,42,Syn,0.9673855117774541
RandomForest,A_behavior,42,UDP,0.999965783891056
RandomForest,A_behavior,42,UDPLag,0.9572877736252002
RandomForest,A_behavior,43,BENIGN,0.023126089482858804
RandomForest,A_behavior,43,LDAP,0.9999316869897872
RandomForest,A_behavior,43,MSSQL,0.9999652451951482
RandomForest,A_behavior,43,NetBIOS,0.9998965873836608
RandomForest,A_behavior,43,Portmap,0.9987343107267166
RandomForest,A_behavior,43,Syn,0.9754503144207198
RandomForest,A_behavior,43,UDP,0.999965783891056
RandomForest,A_behavior,43,UDPLag,0.9599572877736252
RandomForest,A_behavior,44,BENIGN,0.024036412938214218
RandomForest,A_behavior,44,LDAP,0.9999316869897872
RandomForest,A_behavior,44,MSSQL,0.9999304903902965
RandomForest,A_behavior,44,NetBIOS,0.9998965873836608
RandomForest,A_behavior,44,Portmap,0.9987343107267166
RandomForest,A_behavior,44,Syn,0.9817387288165701
RandomForest,A_behavior,44,UDP,0.999965783891056
RandomForest,A_behavior,44,UDPLag,0.9588894821142552
RandomForest,B_plus_ports,42,BENIGN,0.01231841952353283
RandomForest,B_plus_ports,42,LDAP,0.9999316869897872
RandomForest,B_plus_ports,42,MSSQL,0.9999652451951482
RandomForest,B_plus_ports,42,NetBIOS,1.0
RandomForest,B_plus_ports,42,Portmap,0.9991913651865134
RandomForest,B_plus_ports,42,Syn,0.9993960279958788
RandomForest,B_plus_ports,42,UDP,1.0
RandomForest,B_plus_ports,42,UDPLag,0.981313400961025
RandomForest,B_plus_ports,43,BENIGN,0.014797598295564594
RandomForest,B_plus_ports,43,LDAP,0.9999316869897872
RandomForest,B_plus_ports,43,MSSQL,0.9999652451951482
RandomForest,B_plus_ports,43,NetBIOS,1.0
RandomForest,B_plus_ports,43,Portmap,0.9996484196463101
RandomForest,B_plus_ports,43,Syn,0.9995026112907237
RandomForest,B_plus_ports,43,UDP,1.0
RandomForest,B_plus_ports,43,UDPLag,0.98718633208756
RandomForest,B_plus_ports,44,BENIGN,0.01115630447414294
RandomForest,B_plus_ports,44,LDAP,0.9999316869897872
RandomForest,B_plus_ports,44,MSSQL,0.9999304903902965
RandomForest,B_plus_ports,44,NetBIOS,1.0
RandomForest,B_plus_ports,44,Portmap,0.9989452589389305
RandomForest,B_plus_ports,44,Syn,0.9991473336412406
RandomForest,B_plus_ports,44,UDP,0.999965783891056
RandomForest,B_plus_ports,44,UDPLag,0.9727709556860651
RandomForest,C_plus_ports_inbound,42,BENIGN,0.0055587836529149715
RandomForest,C_plus_ports_inbound,42,LDAP,0.9999316869897872
RandomForest,C_plus_ports_inbound,42,MSSQL,0.9999652451951482
RandomForest,C_plus_ports_inbound,42,NetBIOS,1.0
RandomForest,C_plus_ports_inbound,42,Portmap,0.999894525893893
RandomForest,C_plus_ports_inbound,42,Syn,0.9996091945855686
RandomForest,C_plus_ports_inbound,42,UDP,1.0
RandomForest,C_plus_ports_inbound,42,UDPLag,0.99572877736252
RandomForest,C_plus_ports_inbound,43,BENIGN,0.004493511524307573
RandomForest,C_plus_ports_inbound,43,LDAP,0.9999316869897872
RandomForest,C_plus_ports_inbound,43,MSSQL,0.9999652451951482
RandomForest,C_plus_ports_inbound,43,NetBIOS,1.0
RandomForest,C_plus_ports_inbound,43,Portmap,0.999859367858524
RandomForest,C_plus_ports_inbound,43,Syn,0.9996447223505169
RandomForest,C_plus_ports_inbound,43,UDP,1.0
RandomForest,C_plus_ports_inbound,43,UDPLag,0.996262680192205
RandomForest,C_plus_ports_inbound,44,BENIGN,0.004725934534185551
RandomForest,C_plus_ports_inbound,44,LDAP,0.9999316869897872
RandomForest,C_plus_ports_inbound,44,MSSQL,0.9999652451951482
RandomForest,C_plus_ports_inbound,44,NetBIOS,1.0
RandomForest,C_plus_ports_inbound,44,Portmap,0.999894525893893
RandomForest,C_plus_ports_inbound,44,Syn,0.9996447223505169
RandomForest,C_plus_ports_inbound,44,UDP,1.0
RandomForest,C_plus_ports_inbound,44,UDPLag,0.996262680192205
````

### `results/variant_results.csv`

Nguồn: `results/variant_results.csv:1–4`.

````csv
seed,t_block,t_limit,base_fbr,base_recall,var_fbr_block,var_benign_throttled,var_atk_blocked,var_atk_limited,var_atk_passed
42,0.05,0.0,0.027910129769513847,0.9940314393787661,0.2504938988959907,0.20999418942475306,0.9999599425461663,0.0,4.0057453833784456e-05
43,0.05,0.0,0.023126089482858804,0.9953705028354954,0.22484989347278714,0.20796048808832074,0.9999542200527614,1.1444986809652702e-05,3.4334960428958104e-05
44,0.05,0.0,0.024036412938214218,0.9963662166879352,0.2533023435986829,0.24119697850087157,0.9999599425461663,5.722493404826351e-06,3.4334960428958104e-05
````

### `results/variant_per_family.csv`

Nguồn: `results/variant_per_family.csv:1–25`.

````csv
family,blocked,mitigated,seed
BENIGN,0.2504938988959907,0.4604880883207437,42
LDAP,1.0,1.0,42
MSSQL,1.0,1.0,42
NetBIOS,1.0,1.0,42
Portmap,1.0,1.0,42
Syn,0.9997868334103102,0.9997868334103102,42
UDP,1.0,1.0,42
UDPLag,0.999466097170315,0.999466097170315,42
BENIGN,0.22484989347278714,0.4328103815611079,43
LDAP,1.0,1.0,43
MSSQL,0.9999652451951482,1.0,43
NetBIOS,1.0,1.0,43
Portmap,1.0,1.0,43
Syn,0.9997868334103102,0.9997868334103102,43
UDP,1.0,1.0,43
UDPLag,0.999466097170315,1.0,43
BENIGN,0.2533023435986829,0.49449932209955455,44
LDAP,1.0,1.0,44
MSSQL,1.0,1.0,44
NetBIOS,1.0,1.0,44
Portmap,1.0,1.0,44
Syn,0.9997868334103102,0.9997868334103102,44
UDP,1.0,1.0,44
UDPLag,0.999466097170315,1.0,44
````

### `results/variant_v2_results.csv`

Nguồn: `results/variant_v2_results.csv:1–10`.

````csv
seed,frac,n_cal,t_block,t_limit,base_fbr,base_recall,benign_blocked,benign_limited,benign_passed,attack_blocked,attack_limited,attack_passed
42,0.02,1032,0.3368999999999994,0.25449999999999934,0.02836080477489229,0.9940314393787661,0.053262974821139175,0.04595043282343175,0.900786592355429,0.9994163056727077,0.0004005745383378446,0.00018311978895444323
42,0.05,2581,0.44,0.25,0.02893025342004934,0.9940314393787661,0.03321168627291076,0.06758547574874106,0.8992028379783482,0.9959999771100264,0.003816903101019176,0.00018311978895444323
42,0.1,5163,0.5838000000000011,0.27,0.029440247917877204,0.9940314393787661,0.02076742634557858,0.06893063894807068,0.9103019347063508,0.9870213849578539,0.012784050266382067,0.00019456477576409594
43,0.02,1032,0.3137999999999988,0.23,0.023479188900747065,0.9953705028354954,0.060792916716075736,0.03873670896082849,0.9004703743230957,0.9997195978231636,0.00013733984171583242,0.00014306233512065877
43,0.05,2581,0.43199999999999816,0.23,0.023935248425044343,0.9953705028354954,0.03496503496503497,0.06609716813798447,0.8989377968969806,0.9976079977567825,0.002248939908096756,0.00014306233512065877
43,0.1,5163,0.54,0.24,0.024339854089999353,0.9953705028354954,0.01921793961305873,0.07265371123593088,0.9081283491510104,0.9927782133231091,0.007078724341770196,0.00014306233512065877
44,0.02,1032,0.3320999999999947,0.21,0.024388315743705286,0.9963662166879352,0.056049646231076326,0.04648405075299419,0.8974663030159294,0.9995879804748525,0.00026323469662201213,0.00014878482852548512
44,0.05,2581,0.44,0.21,0.024852698322086076,0.9963662166879352,0.03394564619054415,0.07041937654182552,0.8956349772676303,0.9978712324534046,0.0019799827180699173,0.00014878482852548512
44,0.1,5163,0.5138000000000011,0.23,0.025394365894075364,0.9963662166879352,0.023328383584048894,0.07030796048808832,0.9063636559278628,0.9958912497353347,0.003954242942735008,0.00015450732193031147
````

### `results/variant_v2_per_family.csv`

Nguồn: `results/variant_v2_per_family.csv:1–25`.

````csv
family,baseline,blocked,limited,passed,seed
BENIGN,0.029440247917877204,0.02076742634557858,0.06893063894807068,0.9103019347063508,42
LDAP,0.9999316869897872,0.9998633739795744,6.831301021279503e-05,6.831301021279503e-05,42
MSSQL,0.9999304903902965,0.9999304903902965,3.475480485177076e-05,3.475480485177076e-05,42
NetBIOS,0.9998965873836608,0.9998621165115478,0.00013788348845225783,0.0,42
Portmap,0.9986991526913476,0.9984530464437648,0.0013008473086523924,0.0002461062475828851,42
Syn,0.9673855117774541,0.9244679717198991,0.0750701673357729,0.00046186094432799235,42
UDP,0.999965783891056,0.999965783891056,3.4216108944090876e-05,0.0,42
UDPLag,0.9572877736252002,0.9535504538174052,0.0405766150560598,0.0058729311265349705,42
BENIGN,0.024339854089999353,0.01921793961305873,0.07265371123593088,0.9081283491510104,43
LDAP,0.9999316869897872,0.9999316869897872,0.0,6.831301021279503e-05,43
MSSQL,0.9999652451951482,0.9999304903902965,3.475480485177076e-05,3.475480485177076e-05,43
NetBIOS,0.9998965873836608,0.9998621165115478,0.00013788348845225783,0.0,43
Portmap,0.9987343107267166,0.9986639946559787,0.0011602151671764583,0.0001757901768449179,43
Syn,0.9754503144207198,0.9596759867836714,0.039933207801897186,0.00039080541443137814,43
UDP,0.999965783891056,0.999965783891056,3.4216108944090876e-05,0.0,43
UDPLag,0.9599572877736252,0.9572877736252002,0.039508809396689805,0.003203416978109984,43
BENIGN,0.025394365894075364,0.023328383584048894,0.07030796048808832,0.9063636559278628,44
LDAP,0.9999316869897872,0.9999316869897872,0.0,6.831301021279503e-05,44
MSSQL,0.9999304903902965,0.9999304903902965,3.475480485177076e-05,3.475480485177076e-05,44
NetBIOS,0.9998965873836608,0.9998965873836608,0.00010341261633919338,0.0,44
Portmap,0.9987343107267166,0.9987343107267166,0.0011250571318074745,0.0001406321414759343,44
Syn,0.9817387288165701,0.978825452090809,0.020783742494759654,0.00039080541443137814,44
UDP,0.999965783891056,0.999965783891056,3.4216108944090876e-05,0.0,44
UDPLag,0.9588894821142552,0.9583555792845702,0.03683929524826481,0.004805125467164976,44
````

## 6. Chọn ngưỡng

- MLP baseline: BLOCK khi score > 0.5; toàn bộ test. Nguồn: `scripts/mlp.py:86–100,170–177`; số liệu gốc ở mục 10.
- V2 MLP: các observation_fraction 0.02, 0.05, 0.10. Sắp theo timestamp dùng stable sort, lấy BENIGN đầu theo số lượng tương ứng, dùng P95/P99 nội suy tuyến tính. Evaluation dùng BENIGN còn lại và toàn bộ ATTACK. Nguồn: `scripts/variant_v2_mlp.py:19–22,118–178,204–211`. Controller nạp duy nhất hàng 0.10 (`docker/detector/live_controller.py:195–204`).
- Ngưỡng, số flow calibration và số benign/attack evaluation của từng hàng được chép nguyên văn trong bảng sau và JSON ở mục 10.

### `results/mlp_v2_results.csv`

Nguồn: `results/mlp_v2_results.csv:1–4`.

````csv
observation_fraction,n_calibration_benign,calibration_start,calibration_end,t_limit,t_block,n_evaluation_benign,n_evaluation_attack,baseline_false_block_rate,baseline_attack_block_rate,benign_passed,benign_limited,benign_blocked,v2_benign_pass_rate,v2_benign_limit_rate,v2_false_block_rate,attack_passed,attack_limited,attack_blocked,v2_attack_pass_rate,v2_attack_limit_rate,v2_attack_block_rate,target_false_block_pass
0.02,1032,2018-11-03T09:18:16.964447,2018-11-03T09:30:37.063235,0.0020918932277709246,0.02370087057352066,50598,174749,0.002450689750583027,0.9982946969653618,46558,3433,607,0.9201549468358433,0.06784853156251235,0.011996521601644335,114,39,174596,0.0006523642481502041,0.0002231772427882277,0.9991244585090616,True
0.05,2581,2018-11-03T09:18:16.964447,2018-11-03T09:46:47.524218,0.0020613307133316994,0.021045057103037834,49049,174749,0.002466920834267773,0.9982946969653618,44885,3526,638,0.9151053028604049,0.07188729637709229,0.013007400762502803,114,36,174599,0.0006523642481502041,0.00020600976257374864,0.999141625989276,True
0.1,5163,2018-11-03T09:18:16.964447,2018-11-03T10:06:35.547994,0.00211855536326766,0.02102060429751873,46467,174749,0.002560957238470312,0.9982946969653618,43145,2708,614,0.928508403813459,0.058277917661996685,0.0132136785245443,114,36,174599,0.0006523642481502041,0.00020600976257374864,0.999141625989276,True
````

## 7. Live

Compose nguyên văn dưới đây. Detector nối cả hai mạng bridge; attacker/client chỉ ở attack_net; victim chỉ ở victim_net. YAML không khai báo publish port. Victim chạy HTTP :8080; proxy mặc định cũng bind :8080 trong detector rồi forward HTTP đến victim. Listener TCP :9090 là tiến trình riêng, accept/recv tối đa 4096 byte/đóng. Nguồn: `docker-compose.yml`, `docker/detector/proxy.py`, `docker/detector/lab_listener.py`.

### `docker-compose.yml`

Nguồn: `docker-compose.yml:1–53`.

````yaml
services:
  attacker:
    image: python:3.11-slim
    container_name: ddos-attacker
    command: sleep infinity
    volumes:
      - ./docker/attacker:/app:ro
      - ./results/live_experiments:/experiments
      - /tmp:/host_tmp:ro
    networks:
      - attack_net

  client:
    image: python:3.11-slim
    container_name: ddos-client
    command: sleep infinity
    volumes:
      - ./docker/client:/app:ro
      - ./results/live_adapt/labels:/adapt
      - /tmp:/host_tmp:ro
    networks:
      - attack_net

  detector:
    build:
      context: ./docker/detector
    container_name: ddos-detector
    working_dir: /app
    volumes:
      - ./docker/detector:/app
      - ./results:/models:ro
      - ./results:/experiment_results
      - /tmp:/host_tmp:ro
    command: python proxy.py
    cap_add:
      - NET_ADMIN
    networks:
      - attack_net
      - victim_net

  victim:
    image: python:3.11-slim
    container_name: ddos-victim
    command: python -m http.server 8080 --bind 0.0.0.0
    networks:
      - victim_net

networks:
  attack_net:
    driver: bridge

  victim_net:
    driver: bridge
````

Packet capture → FlowGenerator → CSV snapshot (sensor) → host /tmp mount read-only vào detector → incremental CSV reader → chọn đủ feature, bỏ snapshot lặp/dữ liệu lỗi → StandardScaler và MLP theo batch → decision → nftables. Nguồn: `tools/CICFlowMeter/src/main/java/cic/cs/unb/ca/jnetpcap/worker/TrafficFlowWorker.java` (dòng 42–92, 151), `docker-compose.yml:24–39`, `docker/detector/live_controller.py:16–24,176–274,375–457`, `docker/detector/csv_stream.py`.

| File trong docker/detector | Chức năng có trong mã |
|---|---|
| Dockerfile | Môi trường detector, dependency inference và nftables |
| proxy.py | HTTP forward sang victim |
| lab_listener.py | TCP listener của lab |
| controller.py | Script kiểm tra firewall bằng điểm giả, ngưỡng cố định và rollback; nguồn `docker/detector/controller.py:1–14` và khối `__main__` |
| live_controller.py | Nạp MLP, quyết định, enforcement, adapt và measurement |
| live_controller_rf.py | Controller RF |
| live_predict.py | Inference RF từ dữ liệu live |
| csv_stream.py | Đọc CSV append theo offset, theo dõi file |
| adaptive_thresholds.py | Hiệu chỉnh, phê duyệt, trạng thái và phiên bản |
| experiment_measurement.py | Đối chiếu marker và ghi thời gian phản ứng |
| report_view.py | Bảng theo IP/report |

## 8. Phản ứng

- PASS khi score ≤ t_limit; LIMIT khi t_limit < score ≤ t_block; BLOCK khi score > t_block. Nguồn: `docker/detector/live_controller.py:95–100`.
- Phạm vi IPv4 nguồn `172.24.0.0/16`, TCP port đích 9090. LIMIT dùng `ct state new`, rate 5/second, burst 5 packets. BLOCK drop theo nguồn/port. Chain riêng theo IP trong `inet ddos_guard`; batch nft nguyên tử. TTL 10 giây, dọn nhánh hết hạn và dọn bảng guard khi controller dừng. Nguồn: `docker/detector/live_controller.py:16–24,103–173,473–590,608–632`.
- Dry-run không gọi nft; replay `--once` chỉ hợp lệ cùng dry-run. Ngưỡng từ rollback áp dụng ở vòng xử lý kế tiếp và rule hiện tại giữ TTL. Nguồn: `docker/detector/live_controller.py:281–324`, `docker/detector/adaptive_thresholds.py:139–165`, `docs/live_adaptation.md`.

## 9. Adaptive threshold

- Nhận snapshot hợp lệ khớp manifest phiên BENIGN, gồm thời hạn, IP và cổng nguồn/đích, protocol. Flow dưới rule đang hoạt động bị loại khỏi nguồn học. Nguồn: `docker/detector/adaptive_thresholds.py:167–207`; `docs/live_adaptation.md`.
- Tối thiểu 100 snapshot/50 flow cho tập hiệu chỉnh và 100 snapshot/50 flow khác cho tập validation. P95 cho LIMIT, P99 cho BLOCK. Từ chối nếu cấu hình ngưỡng bất hợp lệ hoặc t_block > 0.5; từ chối nếu FBR > 0.015 hoặc cao hơn bất kỳ FBR so sánh nào (offline/current) trên cùng validation. FBR tính bằng tỷ lệ score > t_block. Cửa sổ 2000 snapshot, chu kỳ thu mẫu hết hạn sau 900 giây. Nguồn: `docker/detector/adaptive_thresholds.py:32–46,139–145,208–259`.
- Shadow quan sát/kiểm định, apply thực thi sau bootstrap. Lưu `active.json`, `status.json`, `history.jsonl`, `versions/*.json`; phiên bản chứa liên kết hash model/scaler/features và số liệu kiểm định. Bản đã duyệt không hết hạn theo chu kỳ thu mẫu. `rollback-offline` trả ngưỡng mặc định và pause học; `resume` tiếp tục. Nguồn: `docker/detector/adaptive_thresholds.py:26–30,60–108,116–165,239–290`, `docs/live_adaptation.md`.

## 10. Kết quả nguyên văn

### `results/mlp_results.json`

Nguồn: `results/mlp_results.json:1–35`.

````json
{
  "precision": 0.9992839794702594,
  "recall": 0.9982946969653618,
  "f1": 0.9987890932512703,
  "pr_auc": 0.9999394042226339,
  "roc_auc": 0.9997643998591236,
  "false_block_rate": 0.00242107301956227,
  "confusion_matrix": {
    "TN": 51505,
    "FP": 125,
    "FN": 298,
    "TP": 174451
  },
  "threshold": 0.5,
  "decision_rule": "score > 0.5",
  "score_name": "điểm nghi ngờ",
  "pr_auc_method": "average_precision",
  "seed": 42,
  "n_features": 65,
  "train_rows": 373742,
  "test_rows": 226379,
  "invalid_rows_dropped": {
    "train": 0,
    "test": 0
  },
  "validation_fraction_of_train": 0.2,
  "class_weight": {
    "0": 5.0678497576189026,
    "1": 0.5547303465012208
  },
  "epochs_run": 15,
  "best_epoch": 10,
  "fit_seconds": 18.180496506000054,
  "tensorflow_version": "2.22.0-rc0"
}
````

### `results/mlp_v2_summary.json`

Nguồn: `results/mlp_v2_summary.json:1–169`.

````json
{
  "baseline_full_test": {
    "precision": 0.9992839794702594,
    "recall": 0.9982946969653618,
    "f1": 0.9987890932512703,
    "pr_auc": 0.9999394042226339,
    "roc_auc": 0.9997643998591236,
    "false_block_rate": 0.00242107301956227,
    "confusion_matrix": {
      "TN": 51505,
      "FP": 125,
      "FN": 298,
      "TP": 174451
    }
  },
  "baseline_comparison": {
    "status": "matched",
    "absolute_tolerance": 0.0001,
    "signed_differences": {
      "precision": 0.0,
      "recall": 0.0,
      "f1": 0.0,
      "pr_auc": 0.0,
      "roc_auc": 0.0,
      "false_block_rate": 0.0
    }
  },
  "baseline_targets": {
    "recall_ge_0.95": true,
    "false_block_rate_le_0.01": true,
    "pr_auc_ge_0.95": true
  },
  "score_distribution": {
    "BENIGN": {
      "min": 0.0,
      "P50": 4.8049505494418554e-05,
      "P90": 0.0019031542935408607,
      "P95": 0.0026546992943622095,
      "P99": 0.03959080833941533,
      "max": 0.9997838735580444
    },
    "ATTACK": {
      "min": 8.8746159250786e-34,
      "P1": 0.9945295453071594,
      "P5": 0.9945295453071594,
      "P50": 0.9999986886978149,
      "max": 1.0
    }
  },
  "v2": [
    {
      "observation_fraction": 0.02,
      "n_calibration_benign": 1032,
      "calibration_start": "2018-11-03T09:18:16.964447",
      "calibration_end": "2018-11-03T09:30:37.063235",
      "t_limit": 0.0020918932277709246,
      "t_block": 0.02370087057352066,
      "n_evaluation_benign": 50598,
      "n_evaluation_attack": 174749,
      "baseline_false_block_rate": 0.002450689750583027,
      "baseline_attack_block_rate": 0.9982946969653618,
      "benign_passed": 46558,
      "benign_limited": 3433,
      "benign_blocked": 607,
      "v2_benign_pass_rate": 0.9201549468358433,
      "v2_benign_limit_rate": 0.06784853156251235,
      "v2_false_block_rate": 0.011996521601644335,
      "attack_passed": 114,
      "attack_limited": 39,
      "attack_blocked": 174596,
      "v2_attack_pass_rate": 0.0006523642481502041,
      "v2_attack_limit_rate": 0.0002231772427882277,
      "v2_attack_block_rate": 0.9991244585090616,
      "target_false_block_pass": true
    },
    {
      "observation_fraction": 0.05,
      "n_calibration_benign": 2581,
      "calibration_start": "2018-11-03T09:18:16.964447",
      "calibration_end": "2018-11-03T09:46:47.524218",
      "t_limit": 0.0020613307133316994,
      "t_block": 0.021045057103037834,
      "n_evaluation_benign": 49049,
      "n_evaluation_attack": 174749,
      "baseline_false_block_rate": 0.002466920834267773,
      "baseline_attack_block_rate": 0.9982946969653618,
      "benign_passed": 44885,
      "benign_limited": 3526,
      "benign_blocked": 638,
      "v2_benign_pass_rate": 0.9151053028604049,
      "v2_benign_limit_rate": 0.07188729637709229,
      "v2_false_block_rate": 0.013007400762502803,
      "attack_passed": 114,
      "attack_limited": 36,
      "attack_blocked": 174599,
      "v2_attack_pass_rate": 0.0006523642481502041,
      "v2_attack_limit_rate": 0.00020600976257374864,
      "v2_attack_block_rate": 0.999141625989276,
      "target_false_block_pass": true
    },
    {
      "observation_fraction": 0.1,
      "n_calibration_benign": 5163,
      "calibration_start": "2018-11-03T09:18:16.964447",
      "calibration_end": "2018-11-03T10:06:35.547994",
      "t_limit": 0.00211855536326766,
      "t_block": 0.02102060429751873,
      "n_evaluation_benign": 46467,
      "n_evaluation_attack": 174749,
      "baseline_false_block_rate": 0.002560957238470312,
      "baseline_attack_block_rate": 0.9982946969653618,
      "benign_passed": 43145,
      "benign_limited": 2708,
      "benign_blocked": 614,
      "v2_benign_pass_rate": 0.928508403813459,
      "v2_benign_limit_rate": 0.058277917661996685,
      "v2_false_block_rate": 0.0132136785245443,
      "attack_passed": 114,
      "attack_limited": 36,
      "attack_blocked": 174599,
      "v2_attack_pass_rate": 0.0006523642481502041,
      "v2_attack_limit_rate": 0.00020600976257374864,
      "v2_attack_block_rate": 0.999141625989276,
      "target_false_block_pass": true
    }
  ],
  "ties": {
    "0.02": {
      "limit": {
        "scores_equal_threshold": 0,
        "quantile_endpoint_max_tie_count": 1,
        "calibration_rate_strictly_above": 0.050387596899224806
      },
      "block": {
        "scores_equal_threshold": 0,
        "quantile_endpoint_max_tie_count": 1,
        "calibration_rate_strictly_above": 0.01065891472868217
      }
    },
    "0.05": {
      "limit": {
        "scores_equal_threshold": 1,
        "quantile_endpoint_max_tie_count": 1,
        "calibration_rate_strictly_above": 0.049980627663696243
      },
      "block": {
        "scores_equal_threshold": 0,
        "quantile_endpoint_max_tie_count": 1,
        "calibration_rate_strictly_above": 0.010073614877954282
      }
    },
    "0.1": {
      "limit": {
        "scores_equal_threshold": 14,
        "quantile_endpoint_max_tie_count": 14,
        "calibration_rate_strictly_above": 0.04803408870811544
      },
      "block": {
        "scores_equal_threshold": 3,
        "quantile_endpoint_max_tie_count": 3,
        "calibration_rate_strictly_above": 0.009877977919814061
      }
    }
  },
  "quantile_method": "linear (NumPy default)",
  "v2_false_block_target": 0.015,
  "leakage_confirmation": "Scaler không fit lại; MLP không retrain/update weights; threshold chỉ từ earliest BENIGN theo Timestamp; calibration BENIGN bị exclude khỏi evaluation; ATTACK chỉ dùng đánh giá/diagnose, không chọn threshold.",
  "evaluation_protocol": "Exclude calibration BENIGN only; retain all ATTACK (same as RF v2)"
}
````

### `results/live_adapt/validation_comparison.json`

Nguồn: `results/live_adapt/validation_comparison.json:1–11`.

````json
{
  "kind": "read_only_replay_of_live_benign_validation_not_attack_recall_or_live_timing",
  "version": "adapt_1793119923404076109_9023afbe",
  "source_ip": "172.24.0.3",
  "validation_snapshots": 100,
  "validation_flows": 100,
  "offline_false_block_rate": 0.0,
  "adapted_false_block_rate": 0.0,
  "offline_limit_or_block_rate": 0.99,
  "adapted_limit_or_block_rate": 0.05
}
````

### `results/live_experiments.csv`

Nguồn: `results/live_experiments.csv:1–15`.

````csv
experiment_id,source_ip,target_port,t0_ns,t1_ns,t2_ns,first_action,first_score,detection_delay_ms,mitigation_ms,total_response_ms,detection_target_pass,mitigation_target_pass
exp_54384688bd3747a79c8015f01f1c2eb1,172.24.0.2,9090,1793102537150062070,1793102538681454283,1793102538701600734,BLOCK,1.0,1531.392213,20.146451,1551.538664,True,True
exp_00873729be284f19a7e29ba38f970aa3,172.24.0.2,9090,1793102976049988215,1793102978675004670,1793102978699322295,BLOCK,0.9999955892562866,2625.016455,24.317625,2649.33408,True,True
exp_7ee3006e807242049d7f8c1033202680,172.24.0.2,9090,1793103802448075335,1793103804377882242,1793103804382030128,BLOCK,0.9999955892562866,1929.806907,4.147886,1933.954793,True,True
exp_15a4f15afbb0491e90c5fe31f45f25c1,172.24.0.2,9090,1793103945664786866,1793103948618437649,1793103948621623637,BLOCK,0.7210069894790649,2953.650783,3.185988,2956.836771,True,True
exp_c978e525acfe48248ba94ea5a4b3780d,172.24.0.2,9090,1793104543605029501,1793104553546766264,1793104553550512760,LIMIT,0.0038367840461432934,9941.736763,3.746496,9945.483259,False,True
exp_1757974bb3004e849bee2c14eadd6756,172.24.0.2,9090,1793104795855105134,1793104807134944601,1793104807137442138,BLOCK,1.0,11279.839467,2.497537,11282.337004,False,True
exp_e817eea4d1ae488a8ce17db55447594b,172.24.0.4,9090,1793108207892121186,1793108209366998674,1793108209370360698,BLOCK,1.0,1474.877488,3.362024,1478.239512,True,True
exp_64099d78bc1b46e395eb1afe6ca49353,172.24.0.4,9090,1793108258595329519,1793108269716997310,1793108269720305402,LIMIT,0.004260046407580376,11121.667791,3.308092,11124.975883,False,True
exp_0c126fc1486e48d18666f40ea16c7ea4,172.24.0.4,9090,1793120308572283734,1793120309694869741,1793120309697464504,BLOCK,0.9999955892562866,1122.586007,2.594763,1125.18077,True,True
exp_ceaa0bb2b2874388ae03acc0fe2c5608,172.24.0.2,9090,1793249481122746788,1793249481584293657,1793249481586938920,BLOCK,1.0,461.546869,2.645263,464.192132,True,True
exp_c3411bb59810454cbf78564aaacefff0,172.24.0.4,9090,1793333366260317959,1793333367353323760,1793333367356437450,BLOCK,1.0,1093.005801,3.11369,1096.119491,True,True
exp_0411b1a52fed497e9d0a4851d4dc85f4,172.24.0.4,9090,1793333467712442767,1793333468780396742,1793333468784667532,BLOCK,0.9999093413352966,1067.953975,4.27079,1072.224765,True,True
exp_862ed8dc65ae48f0836e6d403a4f6636,172.24.0.3,9090,1793337421303241328,1793337422426826925,1793337422432178400,BLOCK,1.0,1123.585597,5.351475,1128.937072,True,True
exp_fbf2b093afc54b3ea1f14f9172842385,172.24.0.4,9090,1796107466026453799,1796107467164395904,1796107467168373334,BLOCK,1.0,1137.942105,3.97743,1141.919535,True,True
````

### `results/multi_source_demo_summary.json`

Nguồn: `results/multi_source_demo_summary.json:1–27`.

````json
{
  "attack_experiment": {
    "experiment_id": "exp_7ee3006e807242049d7f8c1033202680",
    "source_ip": "172.24.0.2",
    "target_port": "9090",
    "t0_ns": "1793103802448075335",
    "t1_ns": "1793103804377882242",
    "t2_ns": "1793103804382030128",
    "first_action": "BLOCK",
    "first_score": "0.9999955892562866",
    "detection_delay_ms": "1929.806907",
    "mitigation_ms": "4.147886",
    "total_response_ms": "1933.954793",
    "detection_target_pass": "True",
    "mitigation_target_pass": "True"
  },
  "normal_source_ip": "172.24.0.4",
  "normal_connections_success": 15,
  "normal_connections_failed": 0,
  "normal_observed_score": 0.0001451242279,
  "normal_observed_action": "PASS",
  "normal_captured_rows": 1,
  "attack_connections_success": 120,
  "attack_connections_failed": 80,
  "cleanup": "ddos_guard absent; ip nat retained",
  "caveat": "One demo; captured snapshots do not include every connection; no accuracy claim"
}
````

### `results/live_adapt/run_summary.json`

Nguồn: `results/live_adapt/run_summary.json:1–43`.

````json
{
  "version": "adapt_1793119923404076109_9023afbe",
  "thresholds": {
    "t_limit": 0.008577633230015633,
    "t_block": 0.023855138672520794
  },
  "benign_validation": {
    "kind": "read_only_replay_of_live_benign_validation_not_attack_recall_or_live_timing",
    "version": "adapt_1793119923404076109_9023afbe",
    "source_ip": "172.24.0.3",
    "validation_snapshots": 100,
    "validation_flows": 100,
    "offline_false_block_rate": 0.0,
    "adapted_false_block_rate": 0.0,
    "offline_limit_or_block_rate": 0.99,
    "adapted_limit_or_block_rate": 0.05
  },
  "measured_attack": {
    "experiment_id": "exp_0c126fc1486e48d18666f40ea16c7ea4",
    "source_ip": "172.24.0.4",
    "target_port": 9090,
    "t0_ns": 1793120308572283734,
    "t1_ns": 1793120309694869741,
    "first_action": "BLOCK",
    "first_score": 0.9999955892562866,
    "t2_ns": 1793120309697464504,
    "detection_delay_ms": 1122.586007,
    "mitigation_ms": 2.594763,
    "total_response_ms": 1125.18077,
    "detection_target_pass": true,
    "mitigation_target_pass": true,
    "threshold_version": "adapt_1793119923404076109_9023afbe",
    "t_limit": 0.008577633230015633,
    "t_block": 0.023855138672520794,
    "status": "complete"
  },
  "benign_connection_success": 237,
  "benign_connection_fail": 3,
  "later_benign_block_snapshots": 2,
  "controller_running": false,
  "firewall_cleanup": "verified: ddos_guard absent; Docker ip nat retained",
  "caveat": "Trusted lab labels only; adaptation has not eliminated false positives or demonstrated production accuracy"
}
````

### `results/evaluation/integration/runner.lock`

File rỗng.

### `results/evaluation/resources/idle_raw.csv`

Nguồn: `results/evaluation/resources/idle_raw.csv:1–5`.

````csv
2026-10-29T13:06:21+07:00,ddos-detector,0.75%,741.4MiB / 14.76GiB
2026-10-29T13:06:23+07:00,ddos-detector,0.99%,741.6MiB / 14.76GiB
2026-10-29T13:06:25+07:00,ddos-detector,0.97%,741.4MiB / 14.76GiB
2026-10-29T13:06:28+07:00,ddos-detector,0.89%,741.1MiB / 14.76GiB
2026-10-29T13:06:30+07:00,ddos-detector,0.88%,741.4MiB / 14.76GiB
````

### `results/evaluation/security/runner.lock`

File rỗng.

### `results/evaluation/security/security_results.json`

Nguồn: `results/evaluation/security/security_results.json:1–149`.

````json
{
  "suite": "security",
  "generated_at": "2026-10-29T15:56:15.979914+00:00",
  "summary": {
    "PASS": 7,
    "FAIL": 0,
    "SKIP": 0
  },
  "results": [
    {
      "test_id": "SEC-01",
      "name": "Thiếu feature không được đưa vào quyết định",
      "expected": "Từ chối, không gọi firewall",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.389605+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "Từ chối dữ liệu; không gọi nftables",
        "input": "None",
        "missing": true
      },
      "status": "PASS",
      "actual": "Từ chối dữ liệu; không gọi nftables",
      "reason": "",
      "duration_seconds": 0.0065660559994284995
    },
    {
      "test_id": "SEC-02",
      "name": "NaN/Inf không được đưa vào quyết định",
      "expected": "Loại dòng, không gọi firewall",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.396210+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "NaN, +Inf, -Inf đều bị loại; không gọi nftables",
        "variants": [
          {
            "actual": "Từ chối dữ liệu; không gọi nftables",
            "input": "nan",
            "missing": false
          },
          {
            "actual": "Từ chối dữ liệu; không gọi nftables",
            "input": "inf",
            "missing": false
          },
          {
            "actual": "Từ chối dữ liệu; không gọi nftables",
            "input": "-inf",
            "missing": false
          }
        ]
      },
      "status": "PASS",
      "actual": "NaN, +Inf, -Inf đều bị loại; không gọi nftables",
      "reason": "",
      "duration_seconds": 0.020909221000692924
    },
    {
      "test_id": "SEC-03",
      "name": "Feature chứa chữ không được chấp nhận",
      "expected": "Loại dòng, không gọi firewall",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.417145+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "Từ chối dữ liệu; không gọi nftables",
        "input": "not-a-number",
        "missing": false
      },
      "status": "PASS",
      "actual": "Từ chối dữ liệu; không gọi nftables",
      "reason": "",
      "duration_seconds": 0.0064424920001329156
    },
    {
      "test_id": "SEC-04",
      "name": "IP ngoài lab bị chặn trước khi gọi nft",
      "expected": "ValueError; không gọi nftables",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.423616+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "unittest_id": "test_safety.OutOfLabTests.test_guard_rejects_before_any_nft_invocation",
        "tests_run": 1,
        "log": ""
      },
      "status": "PASS",
      "actual": "Đúng kết quả mong đợi",
      "reason": "",
      "duration_seconds": 0.0005244760013738414
    },
    {
      "test_id": "SEC-05",
      "name": "Nguồn/port không tin cậy không được học",
      "expected": "Training nhận 0 mẫu",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.424154+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "unittest_id": "test_adaptive_thresholds.AdaptiveTests.test_unknown_source_or_unreserved_port_never_learns",
        "tests_run": 1,
        "log": ""
      },
      "status": "PASS",
      "actual": "Đúng kết quả mong đợi",
      "reason": "",
      "duration_seconds": 0.0010790659998747287
    },
    {
      "test_id": "SEC-06",
      "name": "Ngưỡng chưa duyệt không được enforce",
      "expected": "can_enforce=False",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.425249+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "Có candidate; chưa duyệt → can_enforce=False",
        "state": "temporary fixture only"
      },
      "status": "PASS",
      "actual": "Có candidate; chưa duyệt → can_enforce=False",
      "reason": "",
      "duration_seconds": 0.002130902999851969
    },
    {
      "test_id": "SEC-07",
      "name": "Controller phục hồi khi sensor xuất hiện lại",
      "expected": "Process còn chạy và phân loại được",
      "mode": "security: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:10.427400+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "unittest_id": "test_safety.ProcessTests.test_missing_sensor_recovers_and_decides_after_creation",
        "tests_run": 1,
        "log": ""
      },
      "status": "PASS",
      "actual": "Đúng kết quả mong đợi",
      "reason": "",
      "duration_seconds": 5.552304911001556
    }
  ],
  "limitations": [
    "Integration bypasses ML inference with explicit synthetic scores; no model accuracy/detection latency claim.",
    "Internal Docker test subnet scopes test-only whitelist; production whitelist/state stay untouched.",
    "SIGKILL has no process cleanup guarantee; no host firewall command is executed."
  ]
}
````

### `results/evaluation/security/security_results.md`

Nguồn: `results/evaluation/security/security_results.md:1–129`.

````md
# Security test cases

| TEST ID | TEST NAME | EXPECTED | ACTUAL | STATUS | DURATION |
|---|---|---|---|---|---|
| SEC-01 | Thiếu feature không được đưa vào quyết định | Từ chối, không gọi firewall | Từ chối dữ liệu; không gọi nftables | PASS | 0.007s |
| SEC-02 | NaN/Inf không được đưa vào quyết định | Loại dòng, không gọi firewall | NaN, +Inf, -Inf đều bị loại; không gọi nftables | PASS | 0.021s |
| SEC-03 | Feature chứa chữ không được chấp nhận | Loại dòng, không gọi firewall | Từ chối dữ liệu; không gọi nftables | PASS | 0.006s |
| SEC-04 | IP ngoài lab bị chặn trước khi gọi nft | ValueError; không gọi nftables | Đúng kết quả mong đợi | PASS | 0.001s |
| SEC-05 | Nguồn/port không tin cậy không được học | Training nhận 0 mẫu | Đúng kết quả mong đợi | PASS | 0.001s |
| SEC-06 | Ngưỡng chưa duyệt không được enforce | can_enforce=False | Có candidate; chưa duyệt → can_enforce=False | PASS | 0.002s |
| SEC-07 | Controller phục hồi khi sensor xuất hiện lại | Process còn chạy và phân loại được | Đúng kết quả mong đợi | PASS | 5.552s |

## SEC-01 — Thiếu feature không được đưa vào quyết định

Timestamp: 2026-10-29T15:56:10.389605+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "Từ chối dữ liệu; không gọi nftables",
  "input": "None",
  "missing": true
}
```

## SEC-02 — NaN/Inf không được đưa vào quyết định

Timestamp: 2026-10-29T15:56:10.396210+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "NaN, +Inf, -Inf đều bị loại; không gọi nftables",
  "variants": [
    {
      "actual": "Từ chối dữ liệu; không gọi nftables",
      "input": "nan",
      "missing": false
    },
    {
      "actual": "Từ chối dữ liệu; không gọi nftables",
      "input": "inf",
      "missing": false
    },
    {
      "actual": "Từ chối dữ liệu; không gọi nftables",
      "input": "-inf",
      "missing": false
    }
  ]
}
```

## SEC-03 — Feature chứa chữ không được chấp nhận

Timestamp: 2026-10-29T15:56:10.417145+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "Từ chối dữ liệu; không gọi nftables",
  "input": "not-a-number",
  "missing": false
}
```

## SEC-04 — IP ngoài lab bị chặn trước khi gọi nft

Timestamp: 2026-10-29T15:56:10.423616+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "unittest_id": "test_safety.OutOfLabTests.test_guard_rejects_before_any_nft_invocation",
  "tests_run": 1,
  "log": ""
}
```

## SEC-05 — Nguồn/port không tin cậy không được học

Timestamp: 2026-10-29T15:56:10.424154+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "unittest_id": "test_adaptive_thresholds.AdaptiveTests.test_unknown_source_or_unreserved_port_never_learns",
  "tests_run": 1,
  "log": ""
}
```

## SEC-06 — Ngưỡng chưa duyệt không được enforce

Timestamp: 2026-10-29T15:56:10.425249+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "Có candidate; chưa duyệt → can_enforce=False",
  "state": "temporary fixture only"
}
```

## SEC-07 — Controller phục hồi khi sensor xuất hiện lại

Timestamp: 2026-10-29T15:56:10.427400+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "unittest_id": "test_safety.ProcessTests.test_missing_sensor_recovers_and_decides_after_creation",
  "tests_run": 1,
  "log": ""
}
```

## Limitations

- Integration bypasses ML inference with explicit synthetic scores; no model accuracy/detection latency claim.
- Internal Docker test subnet scopes test-only whitelist; production whitelist/state stay untouched.
- SIGKILL has no process cleanup guarantee; no host firewall command is executed.
````

### `results/evaluation/unit/runner.lock`

File rỗng.

### `results/evaluation/unit/unit_results.json`

Nguồn: `results/evaluation/unit/unit_results.json:1–116`.

````json
{
  "suite": "unit",
  "generated_at": "2026-10-29T15:56:09.979125+00:00",
  "summary": {
    "PASS": 6,
    "FAIL": 0,
    "SKIP": 0
  },
  "results": [
    {
      "test_id": "UNIT-01",
      "name": "Score thấp được PASS",
      "expected": "0.05 → PASS",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978076+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "score=0.05 → PASS",
        "score": 0.05,
        "action": "PASS"
      },
      "status": "PASS",
      "actual": "score=0.05 → PASS",
      "reason": "",
      "duration_seconds": 4.4121001337771304e-05
    },
    {
      "test_id": "UNIT-02",
      "name": "Score giữa hai ngưỡng được LIMIT",
      "expected": "0.15 → LIMIT",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978129+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "score=0.15 → LIMIT",
        "score": 0.15,
        "action": "LIMIT"
      },
      "status": "PASS",
      "actual": "score=0.15 → LIMIT",
      "reason": "",
      "duration_seconds": 1.3699998817173764e-05
    },
    {
      "test_id": "UNIT-03",
      "name": "Score cao được BLOCK",
      "expected": "0.3 → BLOCK",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978148+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "score=0.3 → BLOCK",
        "score": 0.3,
        "action": "BLOCK"
      },
      "status": "PASS",
      "actual": "score=0.3 → BLOCK",
      "reason": "",
      "duration_seconds": 7.765000191284344e-06
    },
    {
      "test_id": "UNIT-04",
      "name": "Score bằng ngưỡng không vượt mức",
      "expected": "=t_limit: PASS; =t_block: LIMIT",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978159+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "actual": "score=t_limit → PASS; score=t_block → LIMIT"
      },
      "status": "PASS",
      "actual": "score=t_limit → PASS; score=t_block → LIMIT",
      "reason": "",
      "duration_seconds": 6.599999323952943e-06
    },
    {
      "test_id": "UNIT-05",
      "name": "CSV rỗng/ghi dở chờ đủ dòng mới đọc",
      "expected": "Chỉ trả record sau newline",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978169+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "unittest_id": "test_safety.MalformedTests.test_empty_and_half_written_files_wait_then_recover",
        "tests_run": 1,
        "log": ""
      },
      "status": "PASS",
      "actual": "Đúng kết quả mong đợi",
      "reason": "",
      "duration_seconds": 0.0006656309997197241
    },
    {
      "test_id": "UNIT-06",
      "name": "CSV mất rồi tạo lại được đọc",
      "expected": "Đọc record mới khi file xuất hiện",
      "mode": "unit: temporary fixture/mock",
      "timestamp": "2026-10-29T15:56:09.978847+00:00",
      "cleanup_status": "OK",
      "evidence": {
        "unittest_id": "test_csv_stream.StreamTests.test_missing_file_created_later_is_not_history",
        "tests_run": 1,
        "log": ""
      },
      "status": "PASS",
      "actual": "Đúng kết quả mong đợi",
      "reason": "",
      "duration_seconds": 0.00025143099992419593
    }
  ],
  "limitations": [
    "Integration bypasses ML inference with explicit synthetic scores; no model accuracy/detection latency claim.",
    "Internal Docker test subnet scopes test-only whitelist; production whitelist/state stay untouched.",
    "SIGKILL has no process cleanup guarantee; no host firewall command is executed."
  ]
}
````

### `results/evaluation/unit/unit_results.md`

Nguồn: `results/evaluation/unit/unit_results.md:1–98`.

````md
# Unit test cases

| TEST ID | TEST NAME | EXPECTED | ACTUAL | STATUS | DURATION |
|---|---|---|---|---|---|
| UNIT-01 | Score thấp được PASS | 0.05 → PASS | score=0.05 → PASS | PASS | 0.000s |
| UNIT-02 | Score giữa hai ngưỡng được LIMIT | 0.15 → LIMIT | score=0.15 → LIMIT | PASS | 0.000s |
| UNIT-03 | Score cao được BLOCK | 0.3 → BLOCK | score=0.3 → BLOCK | PASS | 0.000s |
| UNIT-04 | Score bằng ngưỡng không vượt mức | =t_limit: PASS; =t_block: LIMIT | score=t_limit → PASS; score=t_block → LIMIT | PASS | 0.000s |
| UNIT-05 | CSV rỗng/ghi dở chờ đủ dòng mới đọc | Chỉ trả record sau newline | Đúng kết quả mong đợi | PASS | 0.001s |
| UNIT-06 | CSV mất rồi tạo lại được đọc | Đọc record mới khi file xuất hiện | Đúng kết quả mong đợi | PASS | 0.000s |

## UNIT-01 — Score thấp được PASS

Timestamp: 2026-10-29T15:56:09.978076+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "score=0.05 → PASS",
  "score": 0.05,
  "action": "PASS"
}
```

## UNIT-02 — Score giữa hai ngưỡng được LIMIT

Timestamp: 2026-10-29T15:56:09.978129+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "score=0.15 → LIMIT",
  "score": 0.15,
  "action": "LIMIT"
}
```

## UNIT-03 — Score cao được BLOCK

Timestamp: 2026-10-29T15:56:09.978148+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "score=0.3 → BLOCK",
  "score": 0.3,
  "action": "BLOCK"
}
```

## UNIT-04 — Score bằng ngưỡng không vượt mức

Timestamp: 2026-10-29T15:56:09.978159+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "actual": "score=t_limit → PASS; score=t_block → LIMIT"
}
```

## UNIT-05 — CSV rỗng/ghi dở chờ đủ dòng mới đọc

Timestamp: 2026-10-29T15:56:09.978169+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "unittest_id": "test_safety.MalformedTests.test_empty_and_half_written_files_wait_then_recover",
  "tests_run": 1,
  "log": ""
}
```

## UNIT-06 — CSV mất rồi tạo lại được đọc

Timestamp: 2026-10-29T15:56:09.978847+00:00; cleanup: OK

Reason: Assertions passed

```json
{
  "unittest_id": "test_csv_stream.StreamTests.test_missing_file_created_later_is_not_history",
  "tests_run": 1,
  "log": ""
}
```

## Limitations

- Integration bypasses ML inference with explicit synthetic scores; no model accuracy/detection latency claim.
- Internal Docker test subnet scopes test-only whitelist; production whitelist/state stay untouched.
- SIGKILL has no process cleanup guarantee; no host firewall command is executed.
````

### Số lần đo theo experiment ID

Đếm trực tiếp từ dòng dữ liệu CSV. “0” biểu thị không có dòng trong CSV cho ID đó. Các file observation được liệt kê riêng theo artifact.

| Experiment ID | Dòng đo CSV và nguồn | Marker/kết quả JSON có trong repo |
|---|---|---|

| exp_00873729be284f19a7e29ba38f970aa3 | 1 (`results/live_experiments.csv:3`) | `results/live_experiments/exp_00873729be284f19a7e29ba38f970aa3.marker.json`, `results/live_experiments/exp_00873729be284f19a7e29ba38f970aa3.response.json` |

| exp_0411b1a52fed497e9d0a4851d4dc85f4 | 1 (`results/live_experiments.csv:13`) | `results/live_experiments/exp_0411b1a52fed497e9d0a4851d4dc85f4.marker.json`, `results/live_experiments/exp_0411b1a52fed497e9d0a4851d4dc85f4.response.json` |

| exp_0c126fc1486e48d18666f40ea16c7ea4 | 1 (`results/live_experiments.csv:10`) | `results/live_experiments/exp_0c126fc1486e48d18666f40ea16c7ea4.marker.json`, `results/live_experiments/exp_0c126fc1486e48d18666f40ea16c7ea4.response.json` |

| exp_15a4f15afbb0491e90c5fe31f45f25c1 | 1 (`results/live_experiments.csv:5`) | `results/live_experiments/exp_15a4f15afbb0491e90c5fe31f45f25c1.marker.json`, `results/live_experiments/exp_15a4f15afbb0491e90c5fe31f45f25c1.response.json` |

| exp_1757974bb3004e849bee2c14eadd6756 | 1 (`results/live_experiments.csv:7`) | `results/live_experiments/exp_1757974bb3004e849bee2c14eadd6756.marker.json`, `results/live_experiments/exp_1757974bb3004e849bee2c14eadd6756.response.json` |

| exp_20404e9bc8644f95a25a208d0aabe54a | 0 (`results/live_experiments.csv`) | `results/live_experiments/exp_20404e9bc8644f95a25a208d0aabe54a.marker.json`, `results/live_experiments/exp_20404e9bc8644f95a25a208d0aabe54a.observation.json` |

| exp_54384688bd3747a79c8015f01f1c2eb1 | 1 (`results/live_experiments.csv:2`) | `results/live_experiments/exp_54384688bd3747a79c8015f01f1c2eb1.marker.json`, `results/live_experiments/exp_54384688bd3747a79c8015f01f1c2eb1.response.json` |

| exp_5e18d6f35ee4401897ba6b4822a2c2df | 0 (`results/live_experiments.csv`) | `results/live_experiments/exp_5e18d6f35ee4401897ba6b4822a2c2df.marker.json`, `results/live_experiments/exp_5e18d6f35ee4401897ba6b4822a2c2df.response.json` |

| exp_64099d78bc1b46e395eb1afe6ca49353 | 1 (`results/live_experiments.csv:9`) | `results/live_experiments/exp_64099d78bc1b46e395eb1afe6ca49353.marker.json`, `results/live_experiments/exp_64099d78bc1b46e395eb1afe6ca49353.response.json` |

| exp_76b092e1c5e245edbffaed1731beb465 | 0 (`results/live_experiments.csv`) | `results/live_experiments/exp_76b092e1c5e245edbffaed1731beb465.marker.json`, `results/live_experiments/exp_76b092e1c5e245edbffaed1731beb465.observation.json` |

| exp_7ee3006e807242049d7f8c1033202680 | 1 (`results/live_experiments.csv:4`) | `results/live_experiments/exp_7ee3006e807242049d7f8c1033202680.marker.json`, `results/live_experiments/exp_7ee3006e807242049d7f8c1033202680.response.json` |

| exp_862ed8dc65ae48f0836e6d403a4f6636 | 1 (`results/live_experiments.csv:14`) | `results/live_experiments/exp_862ed8dc65ae48f0836e6d403a4f6636.marker.json`, `results/live_experiments/exp_862ed8dc65ae48f0836e6d403a4f6636.response.json` |

| exp_c3411bb59810454cbf78564aaacefff0 | 1 (`results/live_experiments.csv:12`) | `results/live_experiments/exp_c3411bb59810454cbf78564aaacefff0.marker.json`, `results/live_experiments/exp_c3411bb59810454cbf78564aaacefff0.response.json` |

| exp_c978e525acfe48248ba94ea5a4b3780d | 1 (`results/live_experiments.csv:6`) | `results/live_experiments/exp_c978e525acfe48248ba94ea5a4b3780d.marker.json`, `results/live_experiments/exp_c978e525acfe48248ba94ea5a4b3780d.response.json` |

| exp_ceaa0bb2b2874388ae03acc0fe2c5608 | 1 (`results/live_experiments.csv:11`) | `results/live_experiments/exp_ceaa0bb2b2874388ae03acc0fe2c5608.marker.json`, `results/live_experiments/exp_ceaa0bb2b2874388ae03acc0fe2c5608.response.json` |

| exp_e817eea4d1ae488a8ce17db55447594b | 1 (`results/live_experiments.csv:8`) | `results/live_experiments/exp_e817eea4d1ae488a8ce17db55447594b.marker.json`, `results/live_experiments/exp_e817eea4d1ae488a8ce17db55447594b.response.json` |

| exp_fbf2b093afc54b3ea1f14f9172842385 | 1 (`results/live_experiments.csv:15`) | `results/live_experiments/exp_fbf2b093afc54b3ea1f14f9172842385.marker.json`, `results/live_experiments/exp_fbf2b093afc54b3ea1f14f9172842385.response.json` |

Tổng số dòng đo hoàn tất được lưu trong CSV: 14 (`results/live_experiments.csv:2–15`). Số lần thực nghiệm từng chạy nhưng không để lại artifact: **KHÔNG TÌM THẤY**.

## 11. Kết quả kiểm thử mới nhất hiện có

- Unit: 6 PASS, 0 FAIL, 0 SKIP theo bảng kết quả lưu tại `results/evaluation/unit/unit_results.md:3–10`. Tên đầy đủ UNIT-01 đến UNIT-06 ở nguyên văn mục 10.
- Security: 7 PASS, 0 FAIL, 0 SKIP theo bảng kết quả lưu tại `results/evaluation/security/security_results.md:3–11`. Tên đầy đủ SEC-01 đến SEC-07 ở nguyên văn mục 10.
- Integration: danh sách tên INT-01 đến INT-06 có trong `docs/security_tests.md:48–61`. Kết quả/số PASS, FAIL và SKIP: **KHÔNG TÌM THẤY**. `results/evaluation/integration/` chỉ có runner.lock rỗng.

```text
56: | INT-01 | PASS không tạo source rule, TCP thành công |
57: | INT-02 | BLOCK đúng IP/cổng, TCP thực sự bị chặn |
58: | INT-03 | Vòng TTL thật gỡ BLOCK, TCP kết nối lại được |
59: | INT-04 | LIMIT có cả accepted/rejected, so với rate/burst đọc từ nft JSON |
60: | INT-05 | Hai IP độc lập: A hết TTL còn B bị BLOCK |
61: | INT-06 | SIGTERM controller test gỡ bảng nft thật và TCP hoạt động lại |
```

## 12. CPU, RAM, throughput và inference

- Log CPU và RAM lúc idle được chép đủ ở `results/evaluation/resources/idle_raw.csv:1–5` trong mục 10. Log CPU/RAM dưới tải tương ứng các lượt live: **KHÔNG TÌM THẤY**.
- Benchmark stream/inference có số dòng, thời gian single-row/batch và thời gian đọc/poll. Artifact tự ghi single-row gồm cold call; kết quả bench không phải T0→T1.
- Controller có log tổng batch inference và thời gian đọc. Các dòng PERFORMANCE dưới đây trích từ log đã lưu.
- Throughput live bền vững được đo riêng bằng flow/s: **KHÔNG TÌM THẤY**. Các bảng RF ở mục 5 có predict_s/us_per_flow nếu artifact ghi.

### `results/streaming_benchmark.json`

Nguồn: `results/streaming_benchmark.json:1–20`.

````json
{
  "type": "technical_benchmark_not_live_detection_delay",
  "real_offline_rows": 384,
  "single_row_inference_ms": 1188.0083849991934,
  "batch_inference_ms": 19.462653999653412,
  "inference_speedup": 61.04041026575046,
  "max_score_abs_difference": 1.6298145055770874e-09,
  "action_mismatches": 0,
  "historical_csv_rows": 39456,
  "historical_csv_bytes": 15866998,
  "full_csv_read_ms": 142.96579500114603,
  "idle_incremental_poll_ms": 0.026292000256944448,
  "tail_bytes_read": 0,
  "tail_new_rows": 0,
  "single_row_timing_includes_cold_first_call": true,
  "class_counts": {
    "BENIGN": 63,
    "ATTACK": 321
  }
}
````

- `results/live_adapt/controller.log:893` — `[00:02:41.367 UTC+07] PERFORMANCE: dòng mới=59341, decisions=498, batches=260, CSV đọc=25488148 bytes/3918.2 ms, MLP batches=1021.5 ms. Không phải detection delay.`

## 13. Đối chiếu các số trong master prompt

Master prompt trước đó chỉ có mục 8 về định dạng slide và không có mục 9. Bảng kiểm bên dưới đối chiếu các số kỹ thuật ở tất cả các phần của prompt đó. “Khớp” bao gồm làm tròn tường minh hoặc đổi đơn vị.

| Số hoặc phát biểu trong master prompt | Trạng thái và nguồn |
|---|---|
| 4 service, 2 mạng bridge; proxy/victim 8080, listener 9090 | Khớp — `docker-compose.yml:1–53`, `docker/detector/proxy.py`, `docker/detector/lab_listener.py`. |
| 65 đầu vào, sigmoid 0–1, 2 ngưỡng; 5/s burst 5, TTL 10 s | Khớp — `scripts/mlp.py:147–156`, `docker/detector/live_controller.py:16–24,95–100,143–159`. |
| Split ngày 12/1, 3/11; 373742 train, 226379 test | Khớp — token split trong `scripts/build_dataset.py:28–34`, đường dẫn ngày trong `data/MANIFEST.json`, counts `results/preprocess_report.json:93,117`; timestamp test tháng 11 trong `results/mlp_v2_summary.json`. |
| Dense 128/64/32/1, dropout 0.2 hai lần, validation 20% | Khớp — `scripts/mlp.py:20–21,136–167`. |
| Recall ≥95%, FBR ≤1%, PR-AUC ≥0.95; mục tiêu v2 ≤1.5% | Khớp — `configs/success_criteria.yaml:4–10`, `scripts/variant_v2_mlp.py:19–22,178`. |
| P95/P99, 0.10, 5163 benign calibration, t_limit 0.00211855536326766, t_block 0.02102060429751873 | Khớp — `scripts/variant_v2_mlp.py:19–22,118–142`, `results/mlp_v2_summary.json` hàng 0.10. |
| Adaptive: 100 snapshot/50 flow ở mỗi nhóm, t_block >0.5, FBR >1.5% | Khớp — `docker/detector/adaptive_thresholds.py:32–46,208–237`. |
| MLP 0.5, precision 99.9284%, recall 99.8295%, F1 99.8789%, PR-AUC 0.999939, ROC-AUC 0.999764, FBR 0.2421%; TN 51505, FP 125, FN 298, TP 174451 | Khớp sau làm tròn — `results/mlp_results.json:2–15`. |
| V2 eval 46467 benign/174749 attack; benign 43145/2708/614; attack 114/36/174599; FBR 1.3214%, attack BLOCK 99.9142%; đối chứng cùng tập 0.2561% và 99.8295% | Khớp sau làm tròn — `results/mlp_v2_summary.json` hàng 0.10; `results/mlp_v2_results.csv:4`. |
| Replay 26/10/2026, 1407 snapshot, 663/740/4 | Khớp với báo cáo replay — `docs/live_mlp.md:76–80`; file đầu vào `tools/CICFlowMeter/data/daily/2026-10-26_Flow.csv`. |
| Adaptive train 100/99, validation 100/100; t_limit 0.008577633230015633, t_block 0.023855138672520794; LIMIT-or-BLOCK 99%→5%, false BLOCK 0% cả hai | Khớp — `docs/live_adaptation.md:144–155`, `results/live_adapt/validation_comparison.json:4–10`, `results/live_adapt/versions/`. |
| T0→T1 1531.392 ms, T1→T2 20.146 ms, tổng 1551.539 ms, mục tiêu 5 s/10 s | Khớp sau làm tròn — `results/live_experiments.csv:2`, `configs/success_criteria.yaml:8–10`, `docs/live_experiments.md:44–55`. |
| 6 unit và 7 security đều PASS | Khớp — `results/evaluation/unit/unit_results.md:3–10`, `results/evaluation/security/security_results.md:3–11`. |
| Mục 8: khoảng 12 slide, 12–15 phút, 3–5 ý và 5 câu hỏi | KHÔNG TÌM THẤY — yêu cầu biên tập của prompt, không phải dữ kiện repo. |
| Mục 9 của master prompt | KHÔNG TÌM THẤY. |

## 14. Giới hạn được ghi nhận

- Capture có thể bỏ lỡ flow ngắn giữa các đợt snapshot/poll. Snapshot đang diễn ra có thể khác phân phối offline. Nguồn: `docs/live_mlp.md:52–54`, `docs/live_experiments.md:75–83`, `docs/multi_source_demo.md:70–76`.
- Replay là dry-run, không phải phép đo T2. Nếu không có first LIMIT/BLOCK hoặc không áp rule thành công, chỉ số có thể thiếu. Nguồn: `docs/live_experiments.md:44–57,66–75`.
- Nhãn adaptive gắn với workflow BENIGN lab do operator điều khiển; validation chỉ dùng benign. Không có bảo đảm attack recall sau đổi ngưỡng. Apply mới có giai đoạn warmup chưa enforce, và mẫu có thể không đủ hoặc bị từ chối. Nguồn: `docs/live_adaptation.md:3–38,54–76`.
- Score sigmoid chưa được xác nhận là xác suất hiệu chuẩn. Nguồn: `scripts/mlp.py:154–156`, `docs/live_mlp.md:41–45`.
- Live enforcement giới hạn phạm vi nguồn lab và port listener, khác port proxy; chạy một controller enforcement cho namespace. Nguồn: `docker/detector/live_controller.py:19–24,103–110,143–159`, `docs/live_mlp.md:36–45`, `docker/detector/proxy.py`.
- Benchmark inference có cold first call và không đo live detection delay. Nguồn: `results/streaming_benchmark.json`, `docs/multi_source_demo.md:187–198`.
- Kết quả integration mới nhất, throughput live bền vững, CPU/RAM dưới tải và chỉ số attack recall độc lập sau adapt: **KHÔNG TÌM THẤY** trong các artifact được liệt kê.
