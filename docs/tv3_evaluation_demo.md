# TV3 — Kiểm thử, thực nghiệm và demo

## Chạy lại

```powershell
python -m pip install -r requirements.txt
python -m pytest -q --junitxml=outputs/tv3_test_results.xml
python scripts/run_phase3_examples.py
python scripts/run_tv3_benchmark.py
```

Kết quả kiểm thử và số liệu theo từng truy vấn nằm trong [báo cáo JUnit](../outputs/tv3_test_results.xml) và [JSON benchmark](../outputs/tv3_benchmark.json). Lần chạy bàn giao có 31 test và 19 subtest đạt, gồm 12 kịch bản ticket. Sáu truy vấn trong benchmark cho cùng trạng thái và tập phép thế với FC và BC.

## Luồng trình bày

1. Dùng SC08 để chỉ ba tầng luật trong cây chứng minh của khuyến nghị khởi động lại router.
2. Dùng SC10 để trình bày hai phép thế cho truy vấn có biến và cây chứng minh riêng cho mỗi nghiệm.
3. Dùng SC11 để chỉ sự kiện `cycle_pruned`, sau đó đối chiếu SC12 về thiếu dữ kiện. Cả hai kết thúc với `UNKNOWN`.
4. Mở bài kiểm thử TV3-08 để minh họa `TIMEOUT` do giới hạn độ sâu hoặc số bước. Schema hiện hành trả danh sách nghiệm rỗng trong trường hợp này.
5. Mở JSON benchmark để giải thích khi nào chi phí dựng closure của FC được tính và vì sao không so số lần khớp head của BC với số lần thỏa toàn bộ body của FC.

## Nhận xét thực nghiệm

Knowledge Base có 62 fact và 20 luật. Mỗi lần đo FC dựng lại closure rồi tìm nghiệm của một query. BC tìm nghiệm và dựng proof theo query. Trung vị của năm lần chạy nằm trong khoảng 4,19–5,18 ms cho FC và 0,18–1,52 ms cho BC trên máy chạy lần này. Số liệu bộ nhớ là đỉnh cấp phát Python đo riêng bằng tracemalloc. Kịch bản dùng lại closure cho nhiều truy vấn chưa được đo.

FC cung cấp số lần kích hoạt toàn bộ thân luật, số lần thử hợp nhất khi dựng closure và số fact suy ra. BC đếm số lần thử hợp nhất goal và số lần khớp head. Hai số đếm rule có ý nghĩa khác nhau. BC chỉ tìm chứng minh theo truy vấn nên không có số fact mới của toàn closure.

## Tích hợp và review

Trace BC được bật qua `BackwardChainingSolver(kb, trace=collector)`. Callback nhận các sự kiện thử fact, thử luật, cắt chu trình, đáp án và trạng thái kết thúc. JSON kết quả truy vấn vẫn theo schema hiện hành. Nếu nhóm muốn trình bày trace FC và BC trên cùng CLI, Trúc và Mạnh cần chốt cách CLI lấy provenance của FC và sự kiện tìm kiếm của BC.
