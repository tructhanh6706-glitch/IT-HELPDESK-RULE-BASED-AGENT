# Bàn giao nhiệm vụ Trúc – Đợt 2 (TV1-04 đến TV1-07)

## Trạng thái bàn giao

Các tài liệu và JSON dưới đây đã được tạo thành bộ thiết kế để TV2/TV3 review. Trạng thái phù hợp trong workbook là **Chờ review**, chưa tự đánh dấu Hoàn thành trước khi Mạnh và Thư xác nhận hợp đồng tương thích.

## Danh sách task và minh chứng

| Task | Kết quả | File minh chứng chính |
|---|---|---|
| TV1-04 – Predicate Vocabulary | 24 Predicate, arity, kiểu đối số, mô tả, ví dụ | `docs/data_dictionary.md`, `data/knowledge_base/predicates.json` |
| TV1-05 – Knowledge Base Horn | 20 Rules, các chuỗi 3 tầng, kiểm tra biến an toàn | `docs/knowledge_base_design.md`, `data/knowledge_base/rules.json` |
| TV1-06 – Facts & Scenarios | 62 Ground Facts duy nhất, 12 scenarios | `data/knowledge_base/facts.json`, `data/scenarios/all_scenarios.json` |
| TV1-07 – Input/Output Schema | Input/Output Schema, ví dụ PROVED/UNKNOWN/TIMEOUT | `docs/input_output_schema.md`, `schemas/`, `examples/` |

## Các điểm cần TV2 xác nhận

1. Grammar chấp nhận expression trong `rules.json` và query trong scenarios.
2. `Predicate(name,args)` và `Rule(body,head)` khớp cấu trúc interface.
3. Constants, variables, AND `&`, implication `=>` dùng đúng mini-Horn grammar.
4. Parser trả thông báo rõ cho sai cú pháp, arity và unsafe head variable.

### Kết quả review TV2

Đã đối chiếu model/interface với code hiện tại; parser nạp được facts, queries
và `additional_rules` của cả 12 scenarios. Kết quả kiểm thử được ghi tại
`tests/test_tv2_components.py`. Workbook nằm ngoài repo nên trạng thái task
không được cập nhật tự động.

## Các điểm cần TV3 xác nhận

1. Output có thể biểu diễn answers nhiều lời giải duy nhất.
2. Substitution có thể serialize thành object variable → constant.
3. Proof Tree có `goal`, `source`, `rule_id`, `substitution`, `children`.
4. Used facts/rules được gắn với từng answer.
5. Status phân biệt UNKNOWN với TIMEOUT/OUT_OF_MEMORY.

## Cảnh báo khi dùng

- Rules và Facts là bộ tri thức minh họa cho dự án học thuật, cần review chuyên môn trước khi tuyên bố khuyến nghị phù hợp với môi trường thực tế.
- `SC11` có `additional_rules` test-only để tạo chu trình; không nhập rule test này vào production KB mặc định.
- `SC07` dùng hai Rule để suy ra cùng một Flag; KB phải giữ một ground fact, trong khi provenance có thể giữ hai nguồn.
- `SC10` dự kiến hai đáp án chỉ vì scenario có cả bằng chứng Gateway và DNS.
