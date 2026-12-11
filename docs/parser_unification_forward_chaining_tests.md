# TV2-14, TV2-15, TV2-16 – Kiểm thử Parser / Unification / Substitution / Forward Chaining

## TV2-14 – Unit tests parser/unify/substitution

Bộ test kiểm tra cú pháp fact/query hợp lệ, hằng có dấu nháy, thiếu dấu ngoặc, predicate không tồn tại, sai arity, fact có biến, unsafe rule, function symbol không hỗ trợ, constant mismatch, predicate mismatch, MGU nhiều biến và áp dụng substitution cho Predicate/Rule.

File test: `tests/unit/test_parser.py`.

## TV2-15 – Unit/integration tests FC

Kiểm tra các ca: suy diễn một bước; chuỗi nhiều tầng; dừng đúng fixpoint; duplicate fact; hai rule cùng suy ra một fact; provenance không bị mất; chu trình hữu hạn không làm treo; closure chỉ chứa ground facts duy nhất.

File test: `tests/unit/test_forward_chaining.py`.

Incremental FC regression coverage lives in `tests/integration/test_incremental_forward_chaining.py`. It first materializes the initial closure, adds `DNSLookupFailed(PC06)`, verifies the four expected derived facts and their provenance, compares the incremental closure to a fresh full FC closure, and confirms a subsequent query is a cache hit. The test uses an isolated KB so it does not mutate the session-scoped shared fixture.

Run only this regression with `python -m pytest tests/integration/test_incremental_forward_chaining.py -q`.

## TV2-16 – Đối chiếu FC với query chuẩn

Chạy closure từ cùng bộ dữ liệu gốc và xác nhận ba kết luận chuẩn:

- `SuspectGatewayIssue(PC01)`
- `Recommend(PC01, RestartRouter)`
- `Flag(T1, NetworkTeam)`

Bằng chứng chi tiết tại `outputs/test_results/fc_standard_query_check.json` và `outputs/test_results/fc_standard_query_check.csv`.

## Kết luận

Các test được chạy bằng `python -m pytest -q`; kết quả lần chạy cuối được ghi trong `validation_report.json` và `outputs/test_results/pytest.log`.
