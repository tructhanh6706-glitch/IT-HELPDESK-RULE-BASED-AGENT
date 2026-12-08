# So sánh Forward Chaining và Backward Chaining

Sáu truy vấn có cùng trạng thái và tập nghiệm trên cùng cơ sở tri thức.

| Truy vấn | Trạng thái | Nghiệm | FC trung vị (ms) | BC trung vị (ms) | FC đỉnh (byte) | BC đỉnh (byte) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Q-BASIC-01 | PROVED | 1 | 10.9505 | 0.3826 | 46762 | 10884 |
| Q-BASIC-02 | PROVED | 1 | 10.4441 | 1.0848 | 46698 | 16260 |
| Q-BASIC-03 | PROVED | 1 | 12.4324 | 2.2804 | 45354 | 19302 |
| Q-VAR-01 | PROVED | 5 | 11.3305 | 1.1905 | 45354 | 19716 |
| Q-VAR-02 | PROVED | 2 | 10.7991 | 1.9841 | 45354 | 19055 |
| Q-VAR-03 | PROVED | 7 | 12.4091 | 4.2740 | 45354 | 34612 |

Thời gian là trung vị của 5 lần chạy. FC dựng closure cho mỗi query. Đỉnh bộ nhớ là số byte cấp phát Python đo bằng tracemalloc trong lần chạy riêng.

Chi tiết cấu hình và số lượt hợp nhất có trong [JSON benchmark](inference_benchmark.json).
