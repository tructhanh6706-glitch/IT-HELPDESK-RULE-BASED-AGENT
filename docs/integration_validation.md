# TV1-14 – Integration Test Log / Issue Register

## Phạm vi

Kiểm tra luồng từ dữ liệu JSON → vocabulary/parser → core model/MGU/substitution → FC/BC → proof/trace → QueryResult schema → CLI và output files.

## Quy tắc phân loại

| Nhóm lỗi | Phạm vi | Owner xử lý ban đầu |
|---|---|---|
| PARSER | Lexer, cú pháp, predicate/arity, unsafe rule | Mạnh (TV2) |
| UNIFY | MGU, variable/constant, substitution/composition | Mạnh (TV2) |
| FC | Fixpoint, ground facts, duplicate, provenance | Mạnh (TV2) |
| BC | SLD, nhiều nghiệm, loop, bound | Thư (TV3) |
| TRACE / PROOF | ProofNode, used facts/rules, trace events | Thư (TV3) |
| DATA / KB | Vocabulary, facts, rules, scenario fixtures | Trúc (TV1), phối hợp TV2/TV3 |
| SCHEMA / CLI / FACADE | Input/output contract, query service, CLI, status semantics | Trúc (TV1) |
| BENCHMARK | Đo chỉ số, so sánh FC/BC, tính tái lập | Thư (TV3), phối hợp TV1/TV2 |

## Kết quả integration

Bảng chi tiết là `outputs/test_results/integration_test_matrix.csv` và `.json`. Issue register được lưu cùng thư mục dưới tên `outputs/test_results/defect_register.csv`.

Không ghi nhận lỗi tự động còn mở trong lần chạy này nếu toàn bộ suite đạt. Trường hợp không có lỗi, defect register có một dòng `NO-DEFECT` để thể hiện đã rà soát các nhóm lỗi và hiện không có lỗi cần gán người xử lý; không tạo defect giả để làm đầy bảng. Khi phát sinh lỗi ở lần chạy sau, ghi ID, nhóm lỗi, bước tái hiện, owner, commit sửa và test retest.

## Tiêu chí đóng task

TV1-14 ở trạng thái `Chờ review` sau khi các kiểm tra tự động đạt. Chuyển sang `Hoàn thành` sau khi cả ba thành viên chạy lại trên repository chung và xác nhận các minh chứng không thay đổi.
