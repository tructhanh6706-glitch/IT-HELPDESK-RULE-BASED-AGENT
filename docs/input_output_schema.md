# P06 – Input / Output JSON Schema

## 1. Mục đích

Quy định định dạng trao đổi dữ liệu chung giữa entry point, Parser, Knowledge Base, Inference Engine và module Explanation. Schema này là thiết kế nhóm đề xuất cho task TV1-07; workbook/PDF yêu cầu JSON input/output nhưng không áp đặt sẵn toàn bộ tên trường.

## 2. Input

File chuẩn: `schemas/input.schema.json`.

CLI input truyền qua `--input` được kiểm tra theo schema này trước khi parse.
Lỗi schema trả về `INVALID_INPUT` kèm đường dẫn JSON và thông báo kiểm tra; lỗi
cú pháp biểu thức và rule không an toàn tiếp tục được báo bởi parser/knowledge base.

Cấu trúc tối thiểu:

```json
{
  "schema_version": "1.0",
  "facts": ["NoInternet(PC01)"],
  "rules": [
    {"id": "R01", "expression": "NoInternet(?d) => SuspectGatewayIssue(?d)"}
  ],
  "queries": [
    {"id": "Q01", "expression": "SuspectGatewayIssue(PC01)", "strategy": "backward"}
  ]
}
```

| Trường | Kiểu | Bắt buộc | Quy định |
|---|---|---|---|
| schema_version | string | Có | Hiện tại `1.0` |
| facts | array[string] | Có | Ground Facts, không có variable, không trùng |
| rules | array[object] | Có | Mỗi Rule có `id` và `expression` |
| queries | array[object] | Có | Mỗi Query có `id`, `expression`, `strategy` |
| strategy | enum | Có | `forward` hoặc `backward` |
| metadata | object | Không | Thông tin bổ sung của scenario/run |

`expression` dùng cú pháp mini-Horn mà TV2 đặc tả. Input phải được validate trước khi Parser/Inference xử lý; không âm thầm bỏ qua dữ liệu sai.

## 3. Output

File chuẩn: `schemas/output.schema.json`.

Mỗi kết quả truy vấn có:

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| schema_version | string | Phiên bản output |
| query_id | string | Mã truy vấn |
| query | string | Biểu thức truy vấn gốc |
| strategy | enum | Chiến lược chạy |
| status | enum | PROVED / UNKNOWN / TIMEOUT / OUT_OF_MEMORY |
| answers | array | Các lời giải duy nhất |
| answers[].substitution | object | Phép thế biến của từng lời giải |
| answers[].proof_tree | object | Cây chứng minh của lời giải |
| answers[].used_facts | array[string] | Facts gốc thực sự dùng trong chứng minh |
| answers[].used_rules | array[string] | Rule ID thực sự dùng trong chứng minh |
| execution.time_ms | number | Thời gian thực thi tính bằng milliseconds |
| error | object | Mã và thông báo lỗi khi chạm giới hạn tài nguyên |

## 4. Quy tắc Status

- `PROVED`: có ít nhất một lời giải; `answers` chứa một hoặc nhiều substitutions.
- `UNKNOWN`: đã kết thúc tìm kiếm nhưng không chứng minh được từ Knowledge Base hiện có; `answers` rỗng.
- `TIMEOUT`: chạm giới hạn thời gian; phải có `error`, không được đổi thành UNKNOWN.
- `OUT_OF_MEMORY`: chạm giới hạn bộ nhớ; phải có `error`, không được đổi thành UNKNOWN.
- `UNSAT` không dùng làm kết quả mặc định cho truy vấn Horn thông thường. Chỉ dùng nếu sau này nhóm định nghĩa rõ một bài toán/ngữ nghĩa có thể kết luận vô nghiệm; thiếu Fact không đủ căn cứ kết luận UNSAT.

## 5. Proof Tree

Mỗi node gồm:

- `goal`: mục tiêu tại node.
- `source`: `FACT` hoặc `RULE`.
- `rule_id`: bắt buộc khi `source` là `RULE`.
- `substitution`: phép thế áp dụng tại node (nếu cần ghi nhận).
- `children`: các subgoals; Fact leaf có danh sách rỗng.

## 6. Nhiều lời giải

Mỗi phần tử trong `answers` là một lời giải riêng, với substitution và proof tree riêng. Không gộp hai phép thế khác nhau vào cùng một answer. Kết quả cần unique theo phép thế quan sát được của Query.

## 7. Ví dụ

- Input mẫu: `examples/input_gateway.json`.
- Output PROVED: `examples/output_gateway_proved.json`.
- Output UNKNOWN: `examples/output_unknown.json`.
- Output TIMEOUT: `examples/output_timeout.json`.

## 8. Hợp đồng giữa các module

- `parse_fact/rule/query`: chuỗi Horn → model (TV2).
- `KnowledgeBase`: nhận Facts, Rules, Vocabulary; loại duplicate ground fact (TV1).
- `solve(query, kb)`: trả answers + proof/trace + status (TV3).
- `run(query, strategy)`: điều phối và chuẩn hóa output (TV1).
- `ProofTree/ProofNode`: xuất text/JSON (TV3).

Các module phải dùng cùng kiểu Predicate/Rule/Substitution; Inference không tự parse chuỗi. Khi schema thay đổi, cả ba thành viên phải review và cập nhật đồng bộ.
