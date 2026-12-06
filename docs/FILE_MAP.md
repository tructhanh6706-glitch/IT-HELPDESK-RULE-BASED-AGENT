# FILE MAP — P06 Đợt 2 / Cả nhóm

Bản đồ này ghi đường dẫn tương đối tính từ thư mục gốc `P06_Dot2_Nhom4/`.

## A. Trúc (TV1) — TV1-04 đến TV1-07

| File | Folder | Nhiệm vụ | Nội dung |
|---|---|---|---|
| `docs/data_dictionary.md` | `docs/` | TV1-04 | Giải thích vocabulary, arity, argument types và ví dụ |
| `data/knowledge_base/predicates.json` | `data/knowledge_base/` | TV1-04 | 24 predicate dùng chung |
| `docs/knowledge_base_design.md` | `docs/` | TV1-05 | Thiết kế Horn KB, các nhánh suy luận và lưu ý ngữ nghĩa |
| `data/knowledge_base/rules.json` | `data/knowledge_base/` | TV1-05 | 20 definite Horn rules |
| `data/knowledge_base/facts.json` | `data/knowledge_base/` | TV1-06 | 62 unique ground facts |
| `data/scenarios/all_scenarios.json` | `data/scenarios/` | TV1-06 | 12 ticket scenarios và expected result |
| `data/queries/basic_queries.json` | `data/queries/` | TV1-06 | Bộ query ground |
| `data/queries/variable_queries.json` | `data/queries/` | TV1-06 | Bộ query có biến |
| `docs/input_output_schema.md` | `docs/` | TV1-07 | Giải thích hợp đồng JSON input/output |
| `schemas/input.schema.json` | `schemas/` | TV1-07 | Schema dữ liệu đầu vào |
| `schemas/output.schema.json` | `schemas/` | TV1-07 và TV3-02 | Schema kết quả truy vấn dùng chung FC/BC |
| `examples/input_gateway.json` | `examples/` | TV1-07 | Ví dụ input |
| `examples/output_gateway_proved.json` | `examples/` | TV1-07 | Output mẫu PROVED |
| `examples/output_unknown.json` | `examples/` | TV1-07 | Output mẫu UNKNOWN |
| `examples/output_timeout.json` | `examples/` | TV1-07 | Output mẫu TIMEOUT |
| `docs/TV1_Dot2_Handoff.md` | `docs/` | TV1-04 → TV1-07 | Bàn giao phần Trúc |

## B. Mạnh (TV2) — TV2-02 và TV2-03

| File | Folder | Nhiệm vụ | Nội dung |
|---|---|---|---|
| `docs/manh/mini_horn_grammar.md` | `docs/manh/` | TV2-02 | Token, EBNF, cú pháp fact/rule/query, ràng buộc và ví dụ đúng/sai |
| `docs/manh/term_predicate_rule_design.md` | `docs/manh/` | TV2-03 | Hợp đồng Term, Variable, Constant, Predicate và Rule; interface Python đề xuất |
| `schemas/horn_ast.schema.json` | `schemas/` | TV2-03 | JSON Schema cho AST đã parse |
| `examples/manh/grammar_and_model_examples.json` | `examples/manh/` | TV2-02, TV2-03 | Ví dụ hợp lệ/không hợp lệ và AST kỳ vọng |

## C. Thư (TV3) — TV3-02

| File | Folder | Nhiệm vụ | Nội dung |
|---|---|---|---|
| `docs/thu/query_result_schema_design.md` | `docs/thu/` | TV3-02 | Hợp đồng QueryResult, status, answers, substitutions, proof tree, used facts/rules và execution time |
| `schemas/output.schema.json` | `schemas/` | TV3-02 | Schema output chuẩn dùng chung (file do TV1 tạo, TV3 xác nhận/tuân theo) |
| `examples/thu/query_multiple_answers_proved.json` | `examples/thu/` | TV3-02 | Query biến trả hai substitution/proof khác nhau |
| `examples/thu/query_unknown.json` | `examples/thu/` | TV3-02 | Query hoàn tất nhưng không có chứng minh → UNKNOWN |
| `examples/thu/query_timeout.json` | `examples/thu/` | TV3-02 | Query chạm step bound → TIMEOUT kèm error |

## D. File điều phối và kiểm tra chung

| File | Folder | Nội dung |
|---|---|---|
| `README.md` | Gốc | Hướng dẫn gói bàn giao cả nhóm |
| `docs/FILE_MAP.md` | `docs/` | Bản đồ file theo thành viên/nhiệm vụ |
| `validation_report.json` | Gốc | Kết quả kiểm tra bộ data Trúc |
| `validation_report_group.json` | Gốc | Kết quả kiểm tra schema AST và output fixtures Mạnh/Thư |
| `MANIFEST.json` | Gốc | SHA-256 phục vụ kiểm tra tính toàn vẹn |

## E. Quy tắc sử dụng khi đưa vào repository

- Giữ nguyên một bộ `data/knowledge_base/` và một bộ `schemas/output.schema.json`; không nhân bản thành phiên bản riêng theo thành viên.
- Mọi thay đổi predicate hoặc arity phải cập nhật đồng thời data dictionary, predicates JSON, facts, rules, scenarios và test.
- Mọi thay đổi output phải cập nhật schema chung và toàn bộ ví dụ trong `examples/` và `examples/thu/`.
- `schemas/horn_ast.schema.json` là schema của AST parser sau khi parse, không thay thế `schemas/input.schema.json` (định dạng file input của hệ thống).
