# Kiểm thử, thực nghiệm và demo

## Chạy kiểm định đầy đủ

Từ thư mục gốc project:

```powershell
python -m pip install -r requirements.txt
python -m pytest -v
python scripts/run_validation.py
```

`run_validation.py` chạy test suite, compileall, scenario validation, benchmark FC/BC, demo, kiểm tra output schema và smoke test CLI. Kết quả tổng hợp hiện tại nằm tại `outputs/test_results/validation_report.json`; chi tiết scenario và benchmark ở `outputs/test_results/validation_suite_report.json` và `outputs/test_results/fc_bc_benchmark.csv`.

Lần chạy đầy đủ test suite cho thay đổi incremental FC ghi nhận **115 tests passed, 19 subtests passed**. Regression riêng nằm tại `tests/integration/test_incremental_forward_chaining.py`. Các số scenario, benchmark parity, schema và demo được ghi trong `outputs/test_results/validation_report.json` và `outputs/test_results/validation_suite_report.json`; chạy `python scripts/run_validation.py` để tái tạo các báo cáo tổng hợp sau khi thay đổi source.

## Nguồn benchmark hiện hành

Bảng benchmark trong [phân tích FC/BC](benchmark_analysis.md) được tạo từ duy nhất `outputs/test_results/fc_bc_benchmark.csv`, với 20 lần chạy cho mỗi strategy/query. File JSON/Markdown trong `outputs/benchmarks/` thuộc lần thực nghiệm thăm dò trước với 5 lần chạy; chúng được giữ làm tư liệu lịch sử và không trộn vào bảng hiện hành.

Benchmark đo median, mean, p95 latency bằng `perf_counter` và peak Python allocations bằng `tracemalloc`. Số memory này không phải RSS toàn tiến trình. Runtime FC lưu closure trong `InferenceEngine` và mở rộng closure theo delta khi KB được thêm facts; các kết quả benchmark hiện có là số liệu lịch sử theo thiết lập ghi trong từng báo cáo. BC tìm chứng minh theo query. Hai chiến lược dùng cách đếm `rule_activations` khác nhau nên không diễn giải chúng như cùng một đại lượng.

## Luồng demo

1. Dùng SC08 để xem chuỗi ba tầng luật dẫn đến khuyến nghị khởi động lại router.
2. Dùng SC10 để xem query biến trả nhiều substitutions và proof tree tương ứng.
3. Dùng SC11 để xem chu trình bị prune; đối chiếu SC12 để phân biệt thiếu bằng chứng (`UNKNOWN`) với kết luận sai.
4. Dùng truy vấn có `--max-depth` hoặc `--max-steps` thấp để xem `TIMEOUT`.
5. Chạy `python main.py --query "Recommend(PC10, ?action)" --strategy backward --replay` để phát lại trace suy luận trong CLI.
6. Chạy `python main.py --triage T100 PC01 --symptom "NoInternet(PC01)" --symptom "WifiAssociated(PC01)" --symptom "GatewayUnreachable(PC01)" --pretty` để xem giả thuyết, team/action cùng bằng chứng.

Các file kết quả mới được lưu ở `outputs/test_results/`, `outputs/inference/` và `outputs/benchmarks/`. Báo cáo tổng hợp là nguồn trạng thái validation hiện hành; `integration_validation.json` là snapshot của giai đoạn tích hợp trước.
