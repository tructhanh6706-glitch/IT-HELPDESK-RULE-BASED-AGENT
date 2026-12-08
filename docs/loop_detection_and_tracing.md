# TV3 – Đợt 4: Loop Detection, Search Bound, Proof Tree và SLD Trace

## TV3-07 – Visited / loop detection

Backward Chaining duy trì `active_path` riêng cho từng nhánh chứng minh. Goal được áp dụng substitution trước khi tạo khóa. Khóa chuẩn hóa biến theo thứ tự xuất hiện (`?x`, `?y` được biểu diễn thành `?V0`, `?V1`) để nhận ra hai goal tương đương dù tên biến đã được standardize-apart.

Khi goal hiện tại đã có trong active path, nhánh được prune, trace ghi `LOOP_DETECTED` với outcome `PRUNED`. Active path là theo nhánh, không dùng một global visited set, để không loại nhầm cùng goal xuất hiện trong hai nhánh độc lập.

## TV3-08 – Depth/step bound

Backward Chaining kiểm tra `max_depth`, `max_steps` và thời gian thực thi. Forward Chaining áp dụng giới hạn bước và thời gian tương ứng. Khi chạm giới hạn bước/độ sâu, kết quả có `status=TIMEOUT` và `error.code=SEARCH_BOUND_REACHED`; khi chạm giới hạn thời gian, mã là `TIME_LIMIT_REACHED`. `UNKNOWN` chỉ được trả nếu tìm kiếm kết thúc bình thường mà không có chứng minh. Cả hai chiến lược trả `OUT_OF_MEMORY` nếu Python phát sinh `MemoryError`.

CLI nhận `--max-depth`, `--max-steps` và `--max-time-ms`; các giá trị phải dương.

## TV3-09 – ProofNode/ProofTree

Mỗi node có `goal`, `source` (`FACT` hoặc `RULE`) và `children`. Node RULE có `rule_id` và `substitution`. Node FACT là lá dựa trên ground fact. Cấu trúc JSON tuân theo `$defs.proofNode` trong `schemas/output.schema.json`.

## TV3-10 – Trace BC/SLD

QueryResult có trường tùy chọn `trace`; mỗi event gồm `event`, `goal`, `outcome`, `depth` và có thể kèm `candidate`, `rule_id`, `substitution`, `message`.

Các event hiện tại:

- `FACT_CANDIDATE`: thử khớp goal với một fact; outcome `MATCH` hoặc `NO_MATCH`.
- `RULE_CANDIDATE`: thử unify goal với head của rule; outcome `HEAD_MATCH` hoặc `NO_MATCH`.
- `RULE_BRANCH`: ghi body của rule sau khi head unify; outcome `PROVED` hoặc `FAILED`.
- `LOOP_DETECTED`: nhánh lặp được prune; outcome `PRUNED`.

Các proof tree thành công lưu premise và rule dùng để chứng minh; trace ngoài proof tree ghi lại cả candidate không khớp và nhánh bị prune. `used_facts` và `used_rules` là danh sách nguồn dùng trong proof tree của từng answer.

## Kiểm thử chính

- Cycle `A(x) :- B(x)` và `B(x) :- A(x)` không có fact gốc: kết thúc có kiểm soát, trạng thái UNKNOWN và có `LOOP_DETECTED`.
- Cấu hình bound thấp: trả TIMEOUT và `SEARCH_BOUND_REACHED`.
- Query thường và query biến: proof tree/trace validate theo output schema.
