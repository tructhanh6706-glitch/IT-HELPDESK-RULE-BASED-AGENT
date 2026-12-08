# TV3-11 đến TV3-15 – Ticket Scenarios, UNKNOWN/Bound và Benchmark

## TV3-11 – Ticket scenarios

Dùng catalog 12 tình huống Helpdesk trong `data/scenarios/all_scenarios.json`, thực thi từng scenario trên một KB cô lập gồm rules dùng chung và facts của chính scenario. Cách cô lập giúp expected substitution của từng ticket không bị facts từ ticket khác làm nhiễu. Bao phủ DNS, gateway, Wi-Fi, timeout, conflict, thiếu dữ liệu, duplicate/provenance, chuỗi 3 tầng, query biến, nhiều nghiệm, loop và unknown.

Kết quả từng case nằm trong `outputs/test_results/scenarios/SC01.json` … `SC12.json`; bảng tổng hợp `ticket_scenario_results.csv/.json`.

## TV3-12 – UNKNOWN và bound

- Query không có chứng minh (`DNSLookupFailed(PC999)`) trả `UNKNOWN` và không có answer.
- SC11 tạo chu trình `RequireGatewayInspection → SuspectGatewayIssue → RequireGatewayInspection`; loop được phát hiện và không lặp vô hạn.
- Query chạm `max_steps` hoặc `max_depth` trả `TIMEOUT` + `SEARCH_BOUND_REACHED`.
- Hệ thống không dùng CWA; không suy ra `FALSE`/`UNSAT` chỉ vì thiếu fact. Schema hiện không định nghĩa các status đó.

## TV3-13, TV3-14 – Benchmark FC vs BC

Dùng cùng Knowledge Base gốc (62 facts, 20 rules, 24 predicates) và cùng ba query cho cả hai chiến lược. Mỗi cặp strategy/query chạy 20 lần. Lưu median/mean/p95 latency bằng `perf_counter`, peak Python allocation bằng `tracemalloc`, cùng các metrics của engine.

Định nghĩa metrics cần đọc cùng số liệu:

- FC `rule_activations`: số lần body rule khớp hoàn chỉnh trong quá trình tính closure.
- BC `rule_activations`: số rule head unifies thành công với goal đang xét.
- `attempted_unifications`: số lần gọi unify cho fact/rule candidate.
- `derived_facts`: số ground facts mới được materialize; BC query-directed nên là 0.
- `peak_tracemalloc_bytes`: peak Python allocations được tracemalloc ghi nhận trong một lần gọi; **không phải** peak RSS toàn tiến trình.

So sánh cùng status và substitution của answers. Kết quả tại `outputs/test_results/fc_bc_benchmark.json/.csv`.

## TV3-15 – Lưu kết quả

Outputs JSON theo từng scenario, QueryResult của benchmark, báo cáo benchmark, log pytest, integration matrix và validation report đều lưu dưới `outputs/test_results/` để chạy lại và tái tạo được.
