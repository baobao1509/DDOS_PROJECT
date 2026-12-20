# Chạy test theo từng loại

Từ `~/ddos-project`, chọn đúng file muốn chạy:

```bash
.venv/bin/python scripts/run_unit_tests.py
.venv/bin/python scripts/run_security_tests.py
.venv/bin/python scripts/run_integration_tests.py
```

Ba lệnh độc lập, không cần chạy controller/CICFlowMeter demo trước. Mỗi dòng
output là **một test case** có ID, nội dung, mong đợi, thực tế, PASS/FAIL/SKIP và
thời gian. Không còn dòng REG-29, không chạy ngầm cả nhóm test cũ.

## Unit — 6 test case

Không cần Docker. Dùng hàm và CSV fixture tạm.

| Case | Kiểm tra |
|---|---|
| UNIT-01 | Score dưới t_limit → PASS |
| UNIT-02 | Score giữa t_limit và t_block → LIMIT |
| UNIT-03 | Score vượt t_block → BLOCK |
| UNIT-04 | Score bằng ngưỡng: dùng dấu > nghiêm ngặt, không tự nâng mức |
| UNIT-05 | CSV rỗng/ghi dở chờ newline trước khi trả record |
| UNIT-06 | CSV missing rồi tạo lại: reader đọc record mới |

Các score/ngưỡng trong unit là fixture, không phải ngưỡng model thật.

## Security — 7 test case

Không cần Docker. Firewall/model được mock; state và CSV đều dùng thư mục tạm.

| Case | Kiểm tra |
|---|---|
| SEC-01 | Thiếu feature bị từ chối, không gọi nft |
| SEC-02 | Giá trị không hữu hạn (NaN/+Inf/-Inf) bị loại, không gọi nft |
| SEC-03 | Feature chứa chữ bị loại, không gọi nft |
| SEC-04 | IP ngoài lab bị từ chối trước khi gọi nft |
| SEC-05 | Source/port không được tin cậy không được đưa vào tập học |
| SEC-06 | Candidate threshold chưa duyệt có can_enforce=False |
| SEC-07 | Process controller riêng phục hồi khi sensor xuất hiện lại |

Một case có thể thử các giá trị của cùng một điều kiện, ví dụ SEC-02 kiểm tra
quy tắc "feature phải hữu hạn" bằng NaN, +Inf, -Inf. Không chạy cả unittest class
hoặc nhóm 29 test trong một dòng báo cáo.

## Integration — 6 test case

Cần Docker Compose v2, quyền truy cập Docker và detector image đã build trên máy.
Không tự build/pull image. TCP, nftables, vòng TTL và SIGTERM cleanup là thật;
model loader/scores được giả lập để chủ động tạo PASS/LIMIT/BLOCK.

| Case | Kiểm tra |
|---|---|
| INT-01 | PASS không tạo source rule, TCP thành công |
| INT-02 | BLOCK đúng IP/cổng, TCP thực sự bị chặn |
| INT-03 | Vòng TTL thật gỡ BLOCK, TCP kết nối lại được |
| INT-04 | LIMIT có cả accepted/rejected, so với rate/burst đọc từ nft JSON |
| INT-05 | Hai IP độc lập: A hết TTL còn B bị BLOCK |
| INT-06 | SIGTERM controller test gỡ bảng nft thật và TCP hoạt động lại |

Mỗi case có preflight và lab Docker internal riêng, timeout 90 giây, bounded
traffic tối đa 100 TCP attempts và cleanup trong finally. Tối đa 3 container/case,
không chạy song song. IP/subnet do Docker cấp, không lấy IP cố định từ demo.
Test-only adapter scope whitelist của instance test theo subnet vừa được cấp;
whitelist/logic của controller bình thường không thay đổi.

Không host networking, không privileged, không publish port; chỉ detector test
có NET_ADMIN. Source code được mount read-only; không mount CSV live, model,
scaler, adaptive state, datasets hoặc experiment logs. Runner chỉ inspect cấu hình
và container demo, không exec/kill/controller hoặc sửa firewall của demo. Không
chạy nft trên host, không flush ruleset/NAT. Cleanup chỉ xóa resource có UUID label
của chính lượt test. Kiểm tra SIGTERM cleanup thật được thực hiện trước khi xóa
container. Không chạy lại 10 experiments, không calibrate/train.

## Kết quả

Mỗi loại có báo cáo riêng:

- `results/evaluation/unit/unit_results.json` và `.md`
- `results/evaluation/security/security_results.json` và `.md`
- `results/evaluation/integration/integration_results.json` và `.md`

Mỗi lần chạy ghi đè báo cáo của đúng loại đó. JSON có evidence, timestamp,
duration, reason, cleanup status từng case. Exit 0 khi không có FAIL/cleanup lỗi.
Docker thiếu/không có quyền/image thiếu thì integration ghi SKIP, không giả PASS.
Luôn xem số SKIP, không chỉ exit code. `runner.lock` ngăn hai lượt cùng loại ghi
đè nhau.

SIGKILL là **giới hạn được ghi trong báo cáo**, không chèn thành test case thứ 7:
process bị SIGKILL không thể chạy finally; TTL hiện do controller quản lý, chưa
có watchdog độc lập được kiểm chứng. Suite không đánh giá độ chính xác MLP,
false block rate live hoặc toàn tuyến CICFlowMeter → MLP thật → firewall.

## Bộ regression cũ (tùy chọn)

29 test cũ vẫn được giữ nguyên để kiểm tra kỹ khi sửa code, độc lập với ba file
chạy gọn bên trên. Chỉ chạy chúng khi chủ động dùng lệnh:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
```
