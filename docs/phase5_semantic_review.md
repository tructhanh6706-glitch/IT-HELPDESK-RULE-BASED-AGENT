# TV1-13 – Review ngữ nghĩa kết luận và giới hạn diễn giải

## Mục tiêu review

Đảm bảo hệ thống không diễn giải kết luận suy diễn vượt quá bằng chứng trong Knowledge Base. Bộ máy là một hệ suy diễn Horn dương cho hỗ trợ Helpdesk; không phải công cụ xác minh nguyên nhân vật lý, không tự thực hiện khuyến nghị và không áp dụng Closed World Assumption.

## Quy ước ngữ nghĩa

| Trạng thái / predicate | Ý nghĩa được phép diễn giải | Không được diễn giải thành |
|---|---|---|
| `PROVED` | Query được suy ra từ facts/rules hiện có bằng chiến lược đang chạy. | Sự kiện ngoài đời đã được xác minh độc lập hoặc nguyên nhân chắc chắn. |
| `SuspectGatewayIssue(device)` | Giả thuyết gateway có căn cứ trong KB; phải xem các fact hỗ trợ và rule đã áp dụng. | Kết luận chắc chắn gateway là nguyên nhân duy nhất. |
| `Recommend(device, action)` | Hệ thống đề xuất hành động kiểm tra/xử lý tiếp theo dựa trên rule. | Hành động đã được thực hiện hoặc chắc chắn sẽ khắc phục sự cố. |
| `UNKNOWN` | Không tìm thấy chứng minh trong KB hiện tại hoặc nhánh chứng minh bị prune theo quy tắc loop đã định nghĩa. | `FALSE`, `UNSAT` hoặc khẳng định sự kiện không xảy ra. |
| `TIMEOUT` | Search chạm `max_depth` hoặc `max_steps`; chưa đủ cơ sở kết luận query không chứng minh được. | `UNKNOWN` sau khi đã tìm hết hoặc `FALSE`. |
| Observation mâu thuẫn | Hai observation dương cùng tồn tại; rule `R16` nhận diện trạng thái conflict. | Engine tự động chọn một observation là đúng và phủ định observation còn lại. |

## Bằng chứng kiểm tra

| Case | Query / tình huống | Kết quả quan sát | Review |
|---|---|---|---|
| SEM-01 | `SuspectGatewayIssue(PC01)` | `PROVED`; proof sử dụng `R01` cùng `NoInternet(PC01)`, `WifiAssociated(PC01)`, `GatewayUnreachable(PC01)`. | Đạt: chỉ được diễn giải là giả thuyết được rule hỗ trợ. |
| SEM-02 | `Recommend(PC10, ?action)` | Có hai hành động được suy ra từ bằng chứng Gateway và DNS. | Đạt: là khuyến nghị, không phải thao tác tự động hoặc cam kết khắc phục. |
| SEM-03 | `DNSLookupFailed(PC999)` trong KB không có bằng chứng | `UNKNOWN`, `answers=[]`, không có error. | Đạt: không áp dụng CWA. |
| SEM-04 | Query bị dừng bởi bound | `TIMEOUT` và `SEARCH_BOUND_REACHED`. | Đạt: tách timeout khỏi unknown. |
| SEM-05 | `SC05` có `GatewayReachable` và `GatewayUnreachable` | Kết quả suy ra hướng thu thập chẩn đoán (`CollectGatewayDiagnostics`). | Đạt: giữ hai observation, không dùng phủ định logic. |

## Ranh giới của biểu diễn hiện tại

- Output schema chỉ cho phép `PROVED`, `UNKNOWN`, `TIMEOUT`, `OUT_OF_MEMORY`; không có trạng thái `FALSE` hay `UNSAT`.
- Mini-Horn hiện không hỗ trợ phủ định logic hoặc Closed World Assumption.
- `PROVED` là kết quả suy diễn nội bộ, không phải xác nhận sự thật ngoài hệ thống.
- Báo cáo và demo cần đọc `proof_tree`, `used_facts`, `used_rules` cùng với `status`, không chỉ đọc nhãn trạng thái.

**Kết luận TV1-13:** PASS. Các diễn giải chính sách ở trên được khóa trong tài liệu và kiểm chứng bằng `tests/test_phase5_tv3_scenarios.py`, `tests/test_phase5_tv3_unknown_bound.py`, `tests/test_phase5_truc_integration_semantics.py`.
