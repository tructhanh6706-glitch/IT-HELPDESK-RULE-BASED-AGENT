# TV3 (Thư) - Tài liệu Backward Chaining/SLD, Proof Tree và thực nghiệm

## 1. Phạm vi phụ trách

TV3 phụ trách Backward Chaining (BC/SLD), tìm nhiều nghiệm, chuẩn hóa QueryResult, loop detection, depth/step bound, trace và proof tree. BC giải một query cụ thể bằng cách lần ngược từ goal về facts/rules có thể chứng minh goal.

## 2. Luồng SLD

Với goal hiện tại, solver thử unify goal với facts trước. Nếu không có fact phù hợp hoặc cần tìm thêm nghiệm, solver thử các rule có head cùng predicate name. Mỗi rule được standardize-apart; nếu head unify thành công, substitution mới được nối với substitution đang có và các body subgoals được giải tuần tự. Một nhánh thành công tạo ProofNode; solver tiếp tục để thu thập mọi substitution duy nhất.

```text
SOLVE(goal, theta, depth, active_path):
  kiểm tra step/depth budget
  áp theta lên goal; tạo canonical key
  nếu key nằm trong active_path: ghi LOOP_DETECTED và prune nhánh
  thử từng fact: unify(goal, fact), yield theta mới nếu thành công
  với từng rule có head phù hợp:
    standardize_apart(rule)
    unify(goal, rule.head)
    nếu thành công: giải tuần tự các premise với substitution đã nối
    nếu mọi premise được chứng minh: tạo ProofNode cho rule
  nếu budget cạn: trả TIMEOUT; nếu tìm hết mà không có chứng minh: UNKNOWN
```

## 3. Nhiều nghiệm, biến và phép thế

Một query có biến có thể tạo nhiều substitution. Ví dụ `Recommend(PC10, ?action)` trả hai nghiệm duy nhất: `?action = RestartRouter` và `?action = CheckDNSSettings`. Các biến nội bộ đã được standardize-apart không được đưa vào substitution hiển thị cho query; chỉ giữ binding của biến query.

Substitution được compose xuyên suốt các premise để biến ở premise sau nhận các binding đã tìm thấy ở premise trước. Việc loại nghiệm trùng dùng khóa chuẩn hóa trên binding của biến query.

## 4. Proof tree và trace

Mỗi ProofNode ghi goal, nguồn `FACT` hoặc `RULE`, mã rule, substitution và children. Node FACT là lá; node RULE có một child cho mỗi premise cần chứng minh. Với SC08, proof tree đi từ `Recommend(PC08, RestartRouter)` xuống `RequireGatewayInspection(PC08)`, tiếp đến `SuspectGatewayIssue(PC08)`, rồi ba facts gốc: `NoInternet`, `WifiAssociated`, `GatewayUnreachable`.

Trace lưu cả nhánh thử thành công và thất bại: `FACT_CANDIDATE`, `RULE_CANDIDATE`, `RULE_BRANCH`, `LOOP_DETECTED`. Điều này giúp giải thích không chỉ kết luận mà cả quá trình tìm kiếm.

## 5. Loop handling và resource bounds

Solver dùng active path riêng cho từng nhánh. Goal key được alpha-normalize để hai goal chỉ khác tên biến vẫn được nhận diện là cùng dạng. Nếu goal đã xuất hiện trên đường chứng minh hiện tại, nhánh bị prune; các nhánh khác vẫn được xét độc lập. `max_depth` và `max_steps` giới hạn tìm kiếm; nếu chạm bound, status là `TIMEOUT` với mã `SEARCH_BOUND_REACHED`, không đổi thành UNKNOWN.

SC11 thêm rule test-only tạo vòng `RequireGatewayInspection -> SuspectGatewayIssue -> RequireGatewayInspection`. Kết quả được phát hiện 1 loop, dừng có kiểm soát và trả UNKNOWN vì không có fact nền chứng minh goal.

## 6. Status semantics

- `PROVED`: tồn tại chứng minh từ facts/rules trong KB.
- `UNKNOWN`: đã tìm hết phần không bị giới hạn nhưng không có chứng minh; không đồng nghĩa FALSE/UNSAT.
- `TIMEOUT`: tìm kiếm dừng vì depth/step bound; chưa thể kết luận không có chứng minh.
- `OUT_OF_MEMORY`: dành cho lỗi tài nguyên nếu môi trường phát sinh; không được giả lập thành UNKNOWN.

Project không dùng Closed World Assumption. `Suspect...` là giả thuyết kỹ thuật được hỗ trợ bởi observations; `Recommend(...)` là đề xuất, không phải hành động hệ thống đã thực thi.

## 7. Thực nghiệm và vị trí file

- BC/SLD: `inference/backward_chaining.py`.
- Proof tree: `explanation/proof_tree.py`.
- Query contract: `schemas/output.schema.json`.
- Unit/integration/scenario tests: `tests/unit/test_backward_chaining.py`, `tests/integration/test_query_integration.py`, `tests/unit/test_backward_search_limits.py`.
- Kết quả: `outputs/test_results/scenarios/`, `outputs/test_results/fc_bc_benchmark.csv`, `outputs/inference/demo_sc08_three_layer_proof.json`, `outputs/inference/demo_cycle_detection.json`.

Kết quả benchmark trước đó dùng cùng KB và 3 query, mỗi cặp strategy/query chạy 20 lần. Median latency (ms) ghi nhận:

| Query | FC | BC |
|---|---:|---:|
| `Recommend(PC10, ?action)` | 20.59 | 3.53 |
| `SuspectGatewayIssue(PC01)` | 20.68 | 1.07 |
| `Flag(T7, NetworkTeam)` | 20.66 | 7.11 |

Các con số là quan sát trên bộ dữ liệu và môi trường hiện tại, không phải bảo đảm tổng quát. Peak memory đo bằng `tracemalloc` là lượng cấp phát Python được theo dõi, không phải RSS toàn tiến trình.
