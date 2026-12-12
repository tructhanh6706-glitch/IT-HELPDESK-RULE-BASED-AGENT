# TV3-13 / TV3-14 – Nhận xét số liệu benchmark FC và BC

## Cấu hình và nguồn số liệu

- Nguồn số liệu duy nhất của bảng này: `outputs/test_results/fc_bc_benchmark.csv`.
- Knowledge Base: 62 ground facts, 20 rules, 24 predicates.
- Mỗi cặp query/strategy được chạy 20 lần; có 6 dòng kết quả.
- Latency lấy trực tiếp median, mean và empirical p95 từ CSV.
- Peak memory lấy trường `peak_tracemalloc_bytes_max`; đây là Python allocations được tracemalloc theo dõi, không phải RSS của toàn tiến trình.
- Các file trong `outputs/benchmarks/` là thực nghiệm thăm dò riêng với 5 repetitions và không được trộn vào bảng này.

## Kết quả theo CSV

| Query ID | Query | Strategy | Runs | Status | Answers | Median (ms) | Mean (ms) | P95 (ms) | Peak traced bytes | Rule activations | Attempted unifications | Derived facts |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BENCH-01 | `Recommend(PC10, ?action)` | forward | 20 | PROVED | 2 | 65.0489 | 67.6621 | 119.2592 | 107279 | 134.0 | 1222.0 | 42.0 |
| BENCH-01 | `Recommend(PC10, ?action)` | backward | 20 | PROVED | 2 | 4.9329 | 5.7621 | 8.6399 | 61365 | 16.0 | 64.0 | 0.0 |
| BENCH-02 | `SuspectGatewayIssue(PC01)` | forward | 20 | PROVED | 1 | 38.04 | 42.7467 | 62.5756 | 106135 | 134.0 | 1222.0 | 42.0 |
| BENCH-02 | `SuspectGatewayIssue(PC01)` | backward | 20 | PROVED | 1 | 1.9765 | 2.1167 | 3.0153 | 22105 | 1.0 | 24.0 | 0.0 |
| BENCH-03 | `Flag(T7, NetworkTeam)` | forward | 20 | PROVED | 1 | 34.3845 | 40.7897 | 58.0004 | 106112 | 134.0 | 1222.0 | 42.0 |
| BENCH-03 | `Flag(T7, NetworkTeam)` | backward | 20 | PROVED | 1 | 12.1301 | 12.2629 | 14.5622 | 124482 | 6.0 | 273.0 | 0.0 |

Kết quả parity: 3/3 query có cùng status và tập substitutions giữa FC và BC.

## Diễn giải

- FC dựng closure cho toàn bộ Knowledge Base trong mỗi lần chạy; vì vậy metrics closure của FC lặp lại giữa các query trên cùng KB.
- BC tìm proof theo query. `rule_activations` của FC đếm lần khớp hoàn chỉnh body; ở BC, chỉ số này đếm lần unify thành công giữa rule head và goal. Không so hai bộ đếm như cùng một đại lượng.
- Kết quả latency và bộ nhớ chỉ mô tả workload, dataset và môi trường của lần chạy này; không khẳng định thuật toán nào luôn nhanh hoặc tiết kiệm bộ nhớ hơn.
