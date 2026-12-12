# Kịch bản thuyết trình demo P06 (khoảng 7-9 phút)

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

## 4. Kết thúc

Chạy validation cuối:

```bash
python scripts/run_validation.py
```

Nêu kết quả validation mới nhất: 117 tests và 19 subtests PASS; 12/12 ticket scenarios, 3/3 FC/BC parity checks, 16/16 JSON Schema records, compileall, CLI và demo đều PASS. GUI lưu lịch sử, mã ticket và fact-review queue trong SQLite tại `data/app_state/helpdesk.sqlite3`; observation mới chờ duyệt, chỉ facts được duyệt mới tham gia suy luận. Các giới hạn chính: màn hình duyệt chưa có xác thực/phân quyền admin, positive Horn clauses, không CWA, không function symbols, chưa kết nối telemetry và không thực thi khuyến nghị.
