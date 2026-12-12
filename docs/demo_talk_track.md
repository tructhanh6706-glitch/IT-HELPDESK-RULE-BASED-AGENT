# Kịch bản thuyết trình P06 (15 phút, trong đó demo 3-5 phút)

## 1. Trúc (TV1) - Giới thiệu và tích hợp

**Giới thiệu:** Đồ án là IT Helpdesk Rule-Based Agent. Người dùng cung cấp quan sát mạng, hệ thống dùng definite Horn rules và hai chiến lược FC/BC để trả kết quả có giải thích.

**Mở kiến trúc:** Chỉ vào `core/`, `parser/`, `inference/`, `explanation/`, `services/` và `main.py`. Nhấn mạnh parser tạo model; inference không nhận chuỗi thô; FC/BC dùng chung KB, Predicate, Rule, MGU và output schema.

**Chạy:**

```bash
python main.py --query "Recommend(PC10, ?action)" --strategy backward --pretty
```

Giải thích kết quả PROVED, substitution và proof tree. Nhấn mạnh Recommend là khuyến nghị, không phải hành động đã thực thi.

## 2. Mạnh (TV2) - Parser, MGU và Forward Chaining

**Parser:** Dùng ví dụ:

```text
NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d) => SuspectGatewayIssue(?d)
```

Nêu biến có dấu `?`, dấu `&` nối premise và `=>` phân tách head. Validator kiểm tra vocabulary/arity, fact ground và rule safety.

**MGU:** Minh họa `unify(?device, PC01)` tạo binding `?device = PC01`; constant khác nhau thì unify thất bại. Standardize-apart đổi tên biến rule thành biến fresh.

**FC:** Giải thích FC áp rule từ facts đến fixpoint; 62 facts ban đầu, thêm 42, closure 104 sau 4 vòng; duplicate không nhân đôi và provenance lưu đường suy ra.

## 3. Thư (TV3) - Backward Chaining, loop và proof tree

**SC08:**

```text
python scripts/run_demo.py
```

Mở `outputs/inference/demo_sc08_three_layer_proof.json`. Trình bày query `Recommend(PC08, RestartRouter)` được chứng minh qua R03, R02, R01 và ba facts nền. Nói rõ thứ tự truy ngược bắt đầu từ goal; proof tree hiển thị từ goal xuống facts.

**Query biến:** `Recommend(PC10, ?action)` trả RestartRouter và CheckDNSSettings.

**UNKNOWN/cycle:** `DNSLookupFailed(PC99)` trả UNKNOWN do không có chứng minh. SC11 phát hiện cycle và prune; UNKNOWN không có nghĩa FALSE. Nếu chạm bound thì hệ thống trả TIMEOUT.

## 4. Demo trực tiếp (3-5 phút)

Mở GUI bằng `streamlit run app.py`, đi qua ba mức tăng dần độ khó:

1. **Một bước:** ticket PC01 với NoInternet, WifiAssociated, GatewayUnreachable; chỉ ra giả thuyết SuspectGatewayIssue và rule/facts hỗ trợ.
2. **Nhiều bước:** mở Replay, theo dõi SuspectGatewayIssue → Recommend và Flag cùng trace/proof tree.
3. **Query biến và dữ liệu thiếu:** chạy `Recommend(PC10, ?action)` để xem nhiều lời giải; sau đó query thiết bị không có facts để thấy UNKNOWN, không phải FALSE.

Nêu rõ ticket và facts quan sát được lưu cục bộ trong SQLite; các file KB gốc không đổi. Khuyến nghị là bước đề xuất, không được hệ thống thực thi.

## 5. Kết thúc và trạng thái kiểm chứng

Chạy validation cuối trước buổi trình bày:

```bash
python scripts/run_validation.py
```

Sau khi chạy, báo số liệu đúng theo `outputs/test_results/validation_report.json`; không đọc số test lịch sử đã ghi cứng ở đây. Các giới hạn chính: positive Horn clauses, không CWA, không function symbols, chưa kết nối telemetry và không thực thi khuyến nghị. Báo cáo nộp cần có liên kết video nếu nhóm chọn video demo.
