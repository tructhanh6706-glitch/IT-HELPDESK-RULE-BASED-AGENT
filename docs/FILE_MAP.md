# FILE MAP - P06 Đợt 2 / Trúc (TV1)

Bảng này ghi rõ từng file nằm trong folder nào, dùng để làm gì và phục vụ nhiệm vụ nào.

## 1. Thư mục gốc

| Đường dẫn | Nội dung |
|---|---|
| `README.md` | Giới thiệu bộ bàn giao, chỉ tiêu và thứ tự đọc. |
| `MANIFEST.json` | Danh sách file trong gói, dung lượng và SHA-256 để đối chiếu tính toàn vẹn. |
| `validation_report.json` | Kết quả kiểm tra số lượng, cấu trúc logic, JSON và schema. |

## 2. `docs/` - Tài liệu thiết kế và bàn giao

| File | Task | Nội dung |
|---|---|---|
| `docs/TV1_Dot2_Handoff.md` | Tổng hợp TV1-04 đến TV1-07 | Kết quả bàn giao, trạng thái và các điểm cần TV2/TV3 review. |
| `docs/data_dictionary.md` | TV1-04 | Predicate vocabulary: tên, arity, kiểu từng đối số, nhóm, ý nghĩa và ví dụ. |
| `docs/knowledge_base_design.md` | TV1-05 | Mô hình KB, 20 Horn Rules, chuỗi suy luận 3 tầng, quy tắc safe head variable và giới hạn. |
| `docs/input_output_schema.md` | TV1-07 | Thuyết minh input/output, status, proof tree, nhiều lời giải và hợp đồng module. |
| `docs/FILE_MAP.md` | Hỗ trợ bàn giao | Bảng định vị từng file và folder trong gói. |

## 3. `data/knowledge_base/` - Dữ liệu Knowledge Base dùng chung

| File | Task | Nội dung |
|---|---|---|
| `data/knowledge_base/predicates.json` | TV1-04 | 24 predicates dưới dạng JSON, kèm arity, argument types, category, description và example. |
| `data/knowledge_base/facts.json` | TV1-06 | 62 ground facts dùng chung, không có biến và không trùng lặp. |
| `data/knowledge_base/rules.json` | TV1-05, TV1-06 | 20 definite Horn rules, mỗi rule có ID, expression và category. |

## 4. `data/scenarios/` - Ticket scenarios

| File | Task | Nội dung |
|---|---|---|
| `data/scenarios/all_scenarios.json` | TV1-06 | 12 scenarios SC01-SC12; mỗi scenario có facts, query, expected result; SC11 có additional rule chỉ để test loop. |

## 5. `data/queries/` - Truy vấn mẫu

| File | Task | Nội dung |
|---|---|---|
| `data/queries/basic_queries.json` | TV1-06 / hỗ trợ TV3 | Các query ground cơ bản để demo truy vấn. |
| `data/queries/variable_queries.json` | TV1-06 / hỗ trợ TV3 | Các query có biến để kiểm tra substitution và nhiều kết quả. |

## 6. `schemas/` - Quy tắc kiểm tra JSON

| File | Task | Nội dung |
|---|---|---|
| `schemas/input.schema.json` | TV1-07 | JSON Schema kiểm tra input facts, rules, queries và strategy. |
| `schemas/output.schema.json` | TV1-07 | JSON Schema kiểm tra query result, substitutions, proof tree, used facts/rules, execution và error. |

## 7. `examples/` - Ví dụ input/output

| File | Task | Nội dung |
|---|---|---|
| `examples/input_gateway.json` | TV1-07 | Input đầy đủ cho tình huống Gateway, gồm facts, rules và query. |
| `examples/output_gateway_proved.json` | TV1-07 | Mẫu output PROVED có substitution và proof tree 3 tầng. |
| `examples/output_unknown.json` | TV1-07 | Mẫu output UNKNOWN khi KB hiện tại không chứng minh được query. |
| `examples/output_timeout.json` | TV1-07 | Mẫu output TIMEOUT khi chạm giới hạn thời gian. |

## 8. Liên kết file với từng task

- **TV1-04:** `docs/data_dictionary.md` + `data/knowledge_base/predicates.json`.
- **TV1-05:** `docs/knowledge_base_design.md` + `data/knowledge_base/rules.json`.
- **TV1-06:** `data/knowledge_base/facts.json` + `data/scenarios/all_scenarios.json` + `data/queries/`.
- **TV1-07:** `docs/input_output_schema.md` + `schemas/` + `examples/`.

**Lưu ý:** `additional_rules` trong SC11 chỉ phục vụ kiểm thử chu trình, không được trộn vào `data/knowledge_base/rules.json` khi nạp KB production mặc định.
