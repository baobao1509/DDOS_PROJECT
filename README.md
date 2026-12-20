# DT023 — Phát hiện DDoS thời gian gần thực và phản ứng tự động an toàn

Hệ thống phát hiện và giảm thiểu DDoS theo luồng mạng bằng mạng nơ-ron đa tầng MLP và chính sách ngưỡng thích ứng. Đây là đề tài cá nhân, được triển khai trong môi trường Docker cô lập phục vụ nghiên cứu và thực nghiệm.

**Giảng viên hướng dẫn:** ThS. Phạm Trọng Huynh

## 1. Giới thiệu

Project kết hợp mô hình học sâu được huấn luyện offline trên CIC-DDoS2019 với pipeline phân tích luồng mạng gần thời gian thực. Controller sử dụng điểm nghi ngờ từ MLP để quyết định PASS, LIMIT hoặc BLOCK và hỗ trợ hiệu chỉnh ngưỡng từ lưu lượng hợp lệ đã được xác nhận mà không cần huấn luyện lại mô hình.

## 2. Kiến trúc hệ thống

``` mermaid
flowchart LR
    A[Luồng mạng] --> B[CICFlowMeter]
    B --> C[CSV snapshot]
    C --> D[Controller]
    D --> E[StandardScaler]
    E --> F[MLP]
    F --> G[Chính sách phản ứng]
    G --> H[PASS]
    G --> I[LIMIT]
    G --> J[BLOCK]
    I --> K[nftables]
    J --> K
```

- Client: nguồn lưu lượng hợp lệ.
- Attacker: nguồn workload thực nghiệm có kiểm soát.
- Detector: thu thập đặc trưng, dự đoán và thực thi chính sách.
- Victim: dịch vụ được bảo vệ.

Client và Attacker thuộc `attack_net`, Victim thuộc `victim_net`, Detector kết nối cả hai mạng. Đường proxy HTTP sử dụng cổng 8080, đường thực nghiệm phát hiện TCP sử dụng cổng 9090. Hai đường có mục đích riêng biệt.

## 3. Công nghệ và dữ liệu

Python, MLP, StandardScaler, CICFlowMeter, Docker Compose và nftables.

Dataset: [CIC-DDoS2019](https://www.unb.ca/cic/datasets/ddos-2019.html).

| Dữ liệu           | Số bản ghi |
|-------------------|-----------:|
| Train sau xử lý   |    373.742 |
| Test sau xử lý    |    226.379 |
| Đặc trưng đầu vào |         65 |

Kiến trúc MLP: 65 → 128 → 64 → 32 → 1. Các lớp ẩn sử dụng ReLU, hai lớp ẩn đầu sử dụng Dropout 0,2, lớp đầu ra sử dụng Sigmoid. Huấn luyện sử dụng Adam, Binary Cross-Entropy, Class Weight và Early Stopping. Điểm sigmoid là điểm nghi ngờ, chưa được chứng minh là xác suất đã hiệu chuẩn.

## 4. Chính sách phản ứng

| Phiên bản             | Mô tả                                                                                              |
|-----------------------|----------------------------------------------------------------------------------------------------|
| V1 Baseline           | Một ngưỡng 0,5, PASS hoặc BLOCK                                                                    |
| V2 Dual Threshold     | Hai ngưỡng cố định P95 và P99, PASS/LIMIT/BLOCK                                                    |
| V3 Adaptive Threshold | Hiệu chỉnh và kiểm định ngưỡng trên lưu lượng BENIGN đã xác nhận, hỗ trợ lưu phiên bản và rollback |

## 5. Cấu trúc repository

Các đường dẫn dưới đây được ghi nhận trong tài liệu kỹ thuật của project, không phải danh sách đầy đủ.

    docker-compose.yml
    data/MANIFEST.json
    scripts/build_dataset.py
    scripts/mlp.py
    scripts/variant_v2_mlp.py
    configs/success_criteria.yaml
    docker/detector/proxy.py
    docker/detector/lab_listener.py
    docker/detector/live_controller.py
    docker/detector/csv_stream.py
    docker/detector/adaptive_thresholds.py
    docs/live_mlp.md
    docs/live_adaptation.md
    docs/live_experiments.md
    docs/security_tests.md
    results/

## 6. Cài đặt

### 6.1. Yêu cầu

- Linux hoặc Ubuntu, Python 3 và môi trường ảo venv.
- Docker Engine và Docker Compose v2.
- Đủ dung lượng lưu dữ liệu nếu huấn luyện lại. Dữ liệu CSV gốc khoảng 31,1 GB, chưa tính dữ liệu trung gian.
- Source code và các artifact mô hình, scaler, ngưỡng tương ứng.

### 6.2. Chuẩn bị môi trường

Mở terminal tại thư mục gốc của repository đã tải về.

``` bash
python3 --version
docker --version
docker compose version
python3 -m venv .venv
source .venv/bin/activate
```

Nếu repository có `requirements.txt` tại thư mục gốc:

``` bash
python -m pip install -r requirements.txt
```

Nếu không, sử dụng tệp khai báo dependency hoặc hướng dẫn cài đặt đi kèm repository. Không tự chọn phiên bản thư viện thay cho cấu hình đã dùng để huấn luyện.

### 6.3. Chuẩn bị dữ liệu và mô hình

Nếu đã có artifact được huấn luyện, sử dụng chúng theo cấu hình hiện có và bỏ qua bước huấn luyện lại.

Nếu cần huấn luyện lại, tải CIC-DDoS2019 từ nguồn chính thức, đối chiếu vị trí dữ liệu với `data/MANIFEST.json`, rồi thực hiện theo thứ tự sau:

``` bash
python scripts/build_dataset.py
python scripts/mlp.py
python scripts/variant_v2_mlp.py
```

Đây là thứ tự script được ghi nhận trong tài liệu kỹ thuật. Cần kiểm tra tham số và đường dẫn đầu vào của từng script trước khi chạy vì source code chưa được cung cấp để xác minh CLI. Khi huấn luyện lại MLP, phải tạo lại ngưỡng tương ứng với artifact mới.

## 7. Chạy chương trình

### 7.1. Khởi động môi trường Docker

Tại thư mục chứa `docker-compose.yml`:

``` bash
docker compose config --services
docker compose up -d --build
docker compose ps
docker compose logs --tail=100
```

Kiểm tra các container đã khởi động thành công. Compose mặc định chạy đường proxy HTTP. Không mặc định coi việc khởi động Compose là đã kích hoạt controller phát hiện.

### 7.2. Chạy pipeline phát hiện

Tham khảo `docs/live_mlp.md` để khởi động listener, CICFlowMeter và controller với artifact phù hợp. Nên bắt đầu bằng chế độ dry-run để kiểm tra dữ liệu đầu vào và quyết định mà không thay đổi firewall. Sau đó mới sử dụng chế độ thực thi trong lab cô lập theo hướng dẫn của repository.

Để theo dõi log:

``` bash
docker compose logs -f
```

Nhấn Ctrl+C để thoát chế độ theo dõi log. Kiểm tra các quyết định PASS, LIMIT, BLOCK trong log controller.

### 7.3. Chạy phiên bản thích ứng

Tham khảo `docs/live_adaptation.md` để chuẩn bị phiên hiệu chỉnh BENIGN có nhãn xác nhận. Chạy chế độ shadow để kiểm định ứng viên ngưỡng trước khi sử dụng apply. Giữ nguyên mô hình và scaler, sử dụng rollback nếu cần khôi phục ngưỡng đã biết.

### 7.4. Dừng hệ thống

``` bash
docker compose down
```

## 8. Kết quả thực nghiệm

Kết quả MLP offline trên toàn bộ tập test, tại ngưỡng 0,5:

| Chỉ số           |  Giá trị |
|------------------|---------:|
| Accuracy         | 99,8131% |
| Precision        | 99,9284% |
| Recall           | 99,8295% |
| F1-score         | 99,8789% |
| False Block Rate |  0,2421% |
| ROC-AUC          | 0,999764 |

So sánh chính sách trên tập đánh giá sau hiệu chỉnh offline:

| Phiên bản | Accuracy | Precision |   Recall | F1-score |
|-----------|---------:|----------:|---------:|---------:|
| V1        | 99,8115% |  99,9318% | 99,8295% | 99,8806% |
| V2        | 99,6546% |  99,6496% | 99,9142% | 99,7817% |
| V3        | 99,6718% |  99,6729% | 99,9124% | 99,7925% |

Trong một thực nghiệm riêng trên 100 snapshot BENIGN kiểm định, tỷ lệ LIMIT hoặc BLOCK giảm từ 99% xuống 5% sau hiệu chỉnh. Kết quả này không đại diện cho khả năng chặn ATTACK sau thích ứng.

## 9. Kiểm thử và tài liệu kỹ thuật

- `docs/security_tests.md`: hướng dẫn kiểm thử an toàn.
- `docs/live_experiments.md`: hướng dẫn thực nghiệm và đo thời gian.
- `results/mlp_results.json`: kết quả MLP offline.
- `results/mlp_v2_summary.json`: kết quả chính sách V2.
- `results/live_adapt/validation_comparison.json`: kết quả kiểm định thích ứng.

## 10. Phạm vi và lưu ý an toàn

Project là nguyên mẫu nghiên cứu, chỉ thực nghiệm với hệ thống thuộc quyền kiểm soát trong lab Docker cô lập. Không tạo lưu lượng tấn công đến hệ thống bên ngoài. Kết quả offline không đảm bảo hiệu quả tương đương trong production. Cần đánh giá thêm tỷ lệ chặn nhầm, khả năng duy trì dịch vụ và khả năng phát hiện ATTACK sau thích ứng.

## 11. Tài liệu tham khảo

1.  Sharafaldin et al., Developing Realistic Distributed Denial of Service (DDoS) Attack Dataset and Taxonomy, 2019. https://doi.org/10.1109/CCST.2019.8888419
2.  R. P. Hilger, From cybersecurity to cyber resilience: a systemic and scalable approach for improving resilience and adaptive capacity, 2026. https://doi.org/10.1093/cybsec/tyag011
3.  [Docker Documentation](https://docs.docker.com/)
4.  [CICFlowMeter](https://github.com/ahlashkari/CICFlowMeter)
5.  [nftables Wiki](https://wiki.nftables.org/)
