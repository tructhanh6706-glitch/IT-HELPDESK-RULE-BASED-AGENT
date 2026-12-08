# TV1 – Đợt 4: Inference Facade, KB Update và CLI

## Phạm vi

- **TV1-10:** tạo `InferenceEngine` làm đầu mối gọi Forward Chaining hoặc Backward Chaining; nhận `KnowledgeBase`, `Predicate`, `strategy`, `query_id` và trả cùng cấu trúc `QueryResult`.
- **TV1-11:** cập nhật Knowledge Base bằng fact ground; fact trùng không được thêm lần hai; chạy lại suy luận để kết luận và provenance/trace phản ánh dữ liệu mới.
- **TV1-12:** tạo `main.py` để nạp JSON, chọn query/strategy, xuất kết quả và lỗi.

## Hợp đồng facade

`InferenceEngine(kb, max_depth=80, max_steps=20000).run(query, strategy, query_id)` nhận `strategy` là `forward` hoặc `backward`. Cả hai trả các trường chung theo `schemas/output.schema.json`: `schema_version`, `query_id`, `query`, `strategy`, `status`, `answers`, `execution`. Các trường mở rộng tùy chọn là `execution.metrics` và `trace`.

- FC: tính closure, match query với các fact trong closure và dựng một proof tree hợp lệ cho từng substitution duy nhất.
- BC: gọi `BackwardChainingSolver`, trả substitutions, proof trees và trace SLD.
- Kết quả được chuẩn hóa về `PROVED` hoặc `UNKNOWN`; BC có thể trả `TIMEOUT` nếu chạm depth/step bound.

## Cập nhật KB

`KnowledgeBase.add_fact(fact)` trả `True` khi thêm mới, `False` khi duplicate. `revision` chỉ tăng khi KB thay đổi thật. `QueryService.add_fact` trả log revision và số facts. Sau cập nhật, query chạy lại trên KB hiện tại; không tái sử dụng closure cũ.

## CLI

Từ thư mục gốc dự án:

```bash
python main.py --pretty
python main.py --query "Recommend(PC10, ?action)" --strategy forward --pretty
python main.py --add-fact "DNSLookupFailed(PC06)" --query "Recommend(PC06, CheckDNSSettings)" --query-id Q-KB-UPDATE --pretty
python main.py --strategy forward --output outputs/phase4/all_forward.json
```

- Mặc định: đọc `data/knowledge_base/` và `data/queries/basic_queries.json`.
- `--input`: nhận một JSON theo `schemas/input.schema.json` (facts/rules/queries).
- `--add-fact`: có thể lặp nhiều lần; chỉ nhận fact ground và phải thuộc vocabulary.
- `--query`: chạy một biểu thức thay cho file query.
- `--strategy`: override chiến lược trong query file.
- `--output`: lưu JSON; khi chạy nhiều query, kết quả được bọc trong `{ "results": [...] }`.

## Giới hạn

Facade hiện chạy đồng bộ, tính closure FC lại khi thực hiện một query forward. Chưa có cache/incremental materialization. Lỗi input/parse/strategy trả thông báo `P06_ERROR` trên stderr và exit code 2.
