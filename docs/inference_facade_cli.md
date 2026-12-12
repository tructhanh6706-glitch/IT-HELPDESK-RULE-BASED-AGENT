# TV1 – Đợt 4: Inference Facade, KB Update và CLI

## Phạm vi

- **TV1-10:** tạo `InferenceEngine` làm đầu mối gọi Forward Chaining hoặc Backward Chaining; nhận `KnowledgeBase`, `Predicate`, `strategy`, `query_id` và trả cùng cấu trúc `QueryResult`.
- **TV1-11:** cập nhật Knowledge Base bằng fact ground; fact trùng không được thêm lần hai; chạy lại suy luận để kết luận và provenance/trace phản ánh dữ liệu mới.
- **TV1-12:** tạo `main.py` để nạp JSON, chọn query/strategy, xuất kết quả và lỗi.

## Hợp đồng facade

`InferenceEngine(kb, max_depth=80, max_steps=20000).run(query, strategy, query_id)` nhận `strategy` là `forward` hoặc `backward`. Cả hai trả các trường chung theo `schemas/output.schema.json`: `schema_version`, `query_id`, `query`, `strategy`, `status`, `answers`, `execution`. Các trường mở rộng tùy chọn là `execution.metrics` và `trace`.

- FC: giữ closure trong `InferenceEngine`; ở lần chạy đầu, vật chất hóa toàn bộ KB. Khi chỉ thêm facts, semi-naive incremental evaluation chỉ kích hoạt các rule có premise khớp với frontier facts mới và tiếp tục đến fixpoint. Query sau dùng closure đã cập nhật.
- BC: gọi `BackwardChainingSolver`, trả substitutions, proof trees và trace SLD.
- Kết quả được chuẩn hóa về `PROVED` hoặc `UNKNOWN`; BC có thể trả `TIMEOUT` nếu chạm depth/step bound.

## Cập nhật KB

`KnowledgeBase.add_fact(fact)` trả `True` khi thêm mới, `False` khi duplicate. `revision` chỉ tăng khi KB thay đổi thật. `QueryService.add_fact` trả log revision và số facts. Engine tiếp tục closure từ facts mới và tái sử dụng facts/provenance đã vật chất hóa. Cache được dựng lại nếu rules thay đổi hoặc KB bị giảm facts.

Regression test `tests/integration/test_incremental_forward_chaining.py` kiểm tra delta fact được join với facts cũ, so sánh closure với phép tính full độc lập, xác nhận provenance và cache hit sau lần mở rộng.

## CLI

Từ thư mục gốc dự án:

```bash
python main.py --pretty
python main.py --query "Recommend(PC10, ?action)" --strategy forward --pretty
python main.py --add-fact "DNSLookupFailed(PC06)" --query "Recommend(PC06, CheckDNSSettings)" --query-id Q-KB-UPDATE --pretty
python main.py --strategy forward --output outputs/inference/query_integration/all_forward.json
python main.py --query "Recommend(PC10, ?action)" --strategy backward --replay
python main.py --triage T100 PC01 --symptom "NoInternet(PC01)" --symptom "WifiAssociated(PC01)" --symptom "GatewayUnreachable(PC01)" --pretty
```

- Mặc định: đọc `data/knowledge_base/` và `data/queries/basic_queries.json`.
- `--input`: nhận một JSON theo `schemas/input.schema.json` (facts/rules/queries); schema được kiểm tra trước khi parse.
- `--max-steps` và `--max-time-ms`: giới hạn bước và thời gian cho cả FC/BC; mặc định 20.000 bước và 5.000 ms mỗi query.
- `--add-fact`: có thể lặp nhiều lần; chỉ nhận fact ground và phải thuộc vocabulary.
- `--query`: chạy một biểu thức thay cho file query.
- `--strategy`: override chiến lược trong query file.
- `--output`: lưu JSON; khi chạy nhiều query, kết quả được bọc trong `{ "results": [...] }`.
- `--replay`: phát trace tương tác trong terminal; `n`/`b` để tiến/lùi, `Space` để phát/tạm dừng, `q` để thoát. `--replay-delay` đặt khoảng cách giữa các bước.
- `--triage TICKET_ID DEVICE_ID`: chạy Smart Ticket Triage bằng Backward Chaining; tự thêm fact `Ticket(...)` và nhận observation qua cờ `--symptom` lặp được. Mỗi symptom phải là ground fact thuộc nhóm `Observation` và có nhắc đến device ID. Kết quả kèm giả thuyết, nhóm/action cùng proof tree, facts hỗ trợ và rule IDs.

Triage chỉ trả về team, giả thuyết và hành động mà Knowledge Base hiện tại chứng minh được. Chưa có xếp hạng mức độ ưu tiên vì bộ predicate/rules hiện tại chưa định nghĩa priority.

## Giới hạn

Facade hiện chạy đồng bộ. Incremental FC dùng cache theo từng `InferenceEngine` instance; metrics trả `incremental`, `reused_facts` và `cache_hit` để phân biệt lần tính đầu, lần mở rộng delta và lần tái sử dụng closure. Cache trong bộ nhớ không tồn tại sau khi process kết thúc. Lỗi input/parse/strategy trả thông báo `P06_ERROR` trên stderr và exit code 2.


---

## Query-Service Integration and Validation

# P06 – Bàn giao Đợt 4 của Nhóm 4

## Phạm vi và thành viên

| Thành viên | Task | Đầu ra chính |
|---|---|---|
| Trúc (TV1) | TV1-10, TV1-11, TV1-12 | Facade FC/BC, cập nhật KB, CLI |
| Mạnh (TV2) | TV2-08 đến TV2-13 | MGU, substitution, standardize-apart, FC fixpoint và provenance |
| Thư (TV3) | TV3-07 đến TV3-10 | Loop detection, depth/step bound, proof tree và trace SLD |

## Kiểm chứng

- Historical phase-4 unit-test snapshot: 38/38 passed (22 test kế thừa Đợt 3 và 16 test bổ sung Đợt 4); không phải tổng test hiện tại. Tổng hiện tại được ghi trong `docs/evaluation_and_demo.md` và `outputs/test_results/validation_report.json`.
- JSON Schema: 26 QueryResult records hợp lệ, gồm examples từ các đợt trước, outputs Phase 3/4 và CLI outputs.
- Python compileall: PASS.
- CLI mặc định chạy được 3 query trong basic_queries.json; CLI input mode chạy được `examples/input_gateway.json`.
- FC closure: 62 base facts + 42 derived facts = 104 unique ground facts; 4 iterations; 134 rule activations; 1,222 attempted unifications.
- Query biến `Recommend(PC10, ?action)` trả cùng 2 substitutions ở FC và BC.
- Sau khi thêm fact mới `DNSLookupFailed(PC06)`, query `Recommend(PC06, CheckDNSSettings)` được PROVED bằng cả FC và BC; thêm lặp lại không tạo duplicate.
- Cycle A→B→A được BC prune và kết thúc UNKNOWN khi không có fact gốc; depth bound trả TIMEOUT.

## Trạng thái

Các task Đợt 4 có source, tests, docs và outputs tương ứng. Đề xuất trạng thái workbook là `Chờ review`, không phải `Hoàn thành`, cho đến khi TV1/TV2/TV3 review chéo và chạy lại trên repository chung.

## Phạm vi chưa tuyên bố hoàn thành

Đợt 5 – kiểm thử tình huống toàn hệ thống, UNKNOWN/bound theo bộ kịch bản chính thức và benchmark FC/BC công bằng chưa được đánh dấu hoàn thành trong gói này.
