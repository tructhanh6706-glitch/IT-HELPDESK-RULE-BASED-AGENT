# P06 – Bàn giao Đợt 4 của Nhóm 4

## Phạm vi và thành viên

| Thành viên | Task | Đầu ra chính |
|---|---|---|
| Trúc (TV1) | TV1-10, TV1-11, TV1-12 | Facade FC/BC, cập nhật KB, CLI |
| Mạnh (TV2) | TV2-08 đến TV2-13 | MGU, substitution, standardize-apart, FC fixpoint và provenance |
| Thư (TV3) | TV3-07 đến TV3-10 | Loop detection, depth/step bound, proof tree và trace SLD |

## Kiểm chứng

- Unit tests: 38/38 passed (22 test kế thừa Đợt 3 và 16 test bổ sung Đợt 4).
- JSON Schema: 26 QueryResult records hợp lệ, gồm examples từ các đợt trước, outputs Phase 3/4 và CLI outputs.
- Python compileall: PASS.
- CLI mặc định chạy được 3 query trong basic_queries.json; CLI input mode chạy được `examples/input_gateway.json`.
- FC closure: 62 base facts + 42 derived facts = 104 unique ground facts; 4 iterations; 134 rule activations; 1,222 attempted unifications.
- Query biến `Recommend(PC10, ?action)` trả cùng 2 substitutions ở FC và BC.
- Sau khi thêm fact mới `DNSLookupFailed(PC06)`, query `Recommend(PC06, CheckDNSSettings)` được PROVED bằng cả FC và BC; thêm lặp lại không tạo duplicate.
- Cycle A→B→A được BC prune và kết thúc UNKNOWN khi không có fact gốc; depth bound trả TIMEOUT.

## Trạng thái

Các task Đợt 4 có source, tests, docs và outputs tương ứng. Đề xuất trạng thái workbook là `Chờ review`, không phải `Hoàn thành`, cho đến khi TV1/TV2/TV3 review chéo và chạy lại trên repository chung.

## Phạm vi chưa tuyên bố hoàn thành

Đợt 5 – kiểm thử tình huống toàn hệ thống, UNKNOWN/bound theo bộ kịch bản chính thức và benchmark FC/BC công bằng chưa được đánh dấu hoàn thành trong gói này.
