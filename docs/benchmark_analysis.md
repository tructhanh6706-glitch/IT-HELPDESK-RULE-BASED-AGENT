# TV3-13 / TV3-14 – Nhận xét số liệu benchmark FC và BC

## Cấu hình

- Knowledge Base: 62 facts gốc, 20 rules, 24 predicates.
- Queries: `Recommend(PC10, ?action)`, `SuspectGatewayIssue(PC01)`, `Flag(T7, NetworkTeam)`.
- Mỗi tổ hợp query/strategy lặp 20 lần.
- Latency: `perf_counter`, báo median/mean/p95.
- Memory: max `tracemalloc` peak bytes trong các lần chạy; đây là Python allocations được trace, không phải RSS tiến trình.

## So sánh median latency và peak traced memory

| Query | FC median (ms) | BC median (ms) | FC peak (bytes) | BC peak (bytes) | Status / answers |
|---|---:|---:|---:|---:|---|
| Recommend(PC10, ?action) | 20.5927 | 3.5334 | 119,050 | 61,376 | PROVED / 2 = 2 |
| SuspectGatewayIssue(PC01) | 20.6782 | 1.0661 | 117,654 | 20,660 | PROVED / 1 = 1 |
| Flag(T7, NetworkTeam) | 20.6578 | 7.1080 | 117,631 | 125,013 | PROVED / 1 = 1 |

Tất cả ba cặp có status và query substitutions khớp nhau (3/3 parity).

## Diễn giải

- FC tính closure toàn KB cho mỗi lần gọi, vì vậy trên dataset này mỗi query đều cần khoảng 1,222 attempted unifications, 134 rule activations, 42 derived facts và 4 iterations.
- BC chỉ mở rộng goal liên quan đến query. Trong ba ví dụ đo, attempted unifications lần lượt là 64, 24 và 273; số rule head match thành công lần lượt là 16, 1 và 6.
- BC có median latency thấp hơn cả ba query trên cấu hình hiện tại. Đây là quan sát trên ba query/dataset đang thử nghiệm, không phải kết luận phổ quát rằng BC luôn nhanh hơn.
- Ở `Flag(T7, NetworkTeam)`, peak `tracemalloc` của BC (125,013 bytes) lớn hơn FC (117,631 bytes). Điều này nhắc rằng trace/search path có thể làm tăng allocations; không được tuyên bố BC luôn dùng ít bộ nhớ.
- Metrics `rule_activations` giữa hai thuật toán có định nghĩa vận hành khác nhau: FC đếm lần body khớp hoàn chỉnh; BC đếm lần rule head unify thành công với goal. Nên đọc chúng cùng định nghĩa trong benchmark JSON, không so sánh như cùng một bộ đếm nội bộ.

Mean latency lần lượt FC/BC là 20.9916/3.5730 ms cho BENCH-01, 20.8488/1.1787 ms cho BENCH-02, và 22.1777/8.0033 ms cho BENCH-03. P95 latency FC/BC lần lượt là 22.4224/3.8295 ms, 22.6023/1.3252 ms và 23.2657/7.6401 ms. Peak max/median, toàn bộ metrics và cấu hình nằm trong `outputs/test_results/fc_bc_benchmark.json`; CSV được lưu tại `outputs/test_results/fc_bc_benchmark.csv`.
