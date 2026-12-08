# TV1 (Trúc) - Tích hợp cuối, báo cáo và bàn giao demo

## 1. Vai trò TV1

TV1 điều phối kiến trúc, Knowledge Base, hợp đồng giữa module, inference facade, cập nhật KB, CLI, review ngữ nghĩa, kiểm thử tích hợp và báo cáo cuối. Các interface phải thống nhất: parser tạo model; inference chỉ nhận model chứ không tự parse chuỗi; FC/BC dùng chung Predicate, Rule, Substitution và MGU; kết quả đầu ra theo `schemas/output.schema.json`.

## 2. Kiến trúc end-to-end

```text
JSON / CLI input
      |
      v
Vocabulary + MiniHornParser + Validator
      |
      v
KnowledgeBase (facts + definite Horn rules)
      |
      v
QueryService / InferenceEngine
      |                         |
      v                         v
Forward Chaining           Backward Chaining / SLD
      |                         |
      +------------+------------+
                   v
       QueryResult + Trace + ProofTree
                   |
                   v
          JSON output / CLI
```

`KnowledgeBase` kiểm tra vocabulary, arity, ground facts và unsafe rules; fact trùng không làm tăng revision. `QueryService` điều phối update và query; `InferenceEngine` chọn FC hoặc BC. CLI hỗ trợ dữ liệu mặc định, input JSON kết hợp, query riêng, override strategy, thêm fact và lưu JSON output.

## 3. Quy tắc diễn giải kết quả

Không dùng Closed World Assumption. Thiếu fact không có nghĩa một mệnh đề sai. `UNKNOWN` phải diễn giải là KB hiện tại chưa cung cấp chứng minh. `TIMEOUT` là ngưỡng tìm kiếm bị chạm. `PROVED` chỉ xác nhận có proof trong KB, không khẳng định nguyên nhân thực tế ngoài đời. Predicate `Suspect...` mô tả giả thuyết; `Recommend(...)` là khuyến nghị.

## 4. Bộ demo cuối

Chạy từ thư mục project:

```bash
python scripts/run_demo.py
```

Demo tự tạo bằng chứng JSON cho parser, MGU, FC fixpoint, SC08 proof ba tầng, query biến hai nghiệm, UNKNOWN và cycle. Tổng hợp kết quả nằm trong `outputs/inference/demo_summary.json`.

Kịch bản trình bày đề xuất:

1. Giới thiệu 24 predicate, 20 rules và 62 facts.
2. Parse một rule Horn, minh họa MGU `?device ↦ PC01`.
3. Chạy FC: closure 104 facts, thêm 42 facts sau 4 iterations.
4. Chạy SC08: SLD truy ngược R03, R02, R01 và kết thúc ở ba fact nền.
5. Query `Recommend(PC10, ?action)`: hiển thị hai nghiệm.
6. Query `DNSLookupFailed(PC99)`: status UNKNOWN.
7. SC11: hiển thị loop detection và giải thích không đồng nhất UNKNOWN với FALSE.

## 5. Bàn giao

Thư mục code nguồn được đặt tại root `P06_Dot6_Nhom4/`. `README.md` nêu lệnh cài đặt, test và demo; `docs/FILE_MAP.md` chỉ vị trí file theo thành viên; report chính ở `docs/Report.md` và bản Word/PDF trong thư mục gốc của gói. Outputs cũ của các đợt được giữ để truy vết. Trước khi nộp, nhóm nên chạy lại lệnh validation trên máy/repository chung và review chéo nội dung.
