# TV3-02 — Thiết kế cấu trúc kết quả truy vấn

**Phụ trách:** Thư (TV3)  
**Phối hợp:** Trúc (TV1)  
**Mục tiêu:** Một output thống nhất cho Forward Chaining và Backward Chaining/SLD; hỗ trợ câu trả lời ground, query có biến, nhiều nghiệm, UNKNOWN và tình huống bị giới hạn tài nguyên.

## 1. Quyết định hợp đồng

Dùng schema chung hiện có tại `schemas/output.schema.json` làm hợp đồng chuẩn. Không tạo một cấu trúc output riêng cho BC và một cấu trúc khác cho FC. Khác biệt giữa hai chiến lược chỉ thể hiện qua trường `strategy` (`forward` hoặc `backward`).

Cấu trúc cấp cao:

```text
QueryResult
├── schema_version
├── query_id
├── query
├── strategy
├── status
├── answers[]
│   ├── substitution
│   ├── proof_tree
│   ├── used_facts[]
│   └── used_rules[]
└── execution
    └── time_ms
```

Khi dừng do giới hạn tài nguyên, thêm `error` với `code` và `message`. Các giá trị `time_ms` trong file ví dụ là số minh họa cấu trúc, không phải kết quả benchmark đo trên engine.

## 2. Ý nghĩa trường

| Trường | Kiểu | Bắt buộc | Ý nghĩa |
|---|---|---|---|
| `schema_version` | string | Có | Phiên bản hợp đồng; hiện tại `1.0` |
| `query_id` | string | Có | Mã query để đối chiếu input/log |
| `query` | string | Có | Biểu thức mini-Horn gốc |
| `strategy` | enum | Có | `forward` hoặc `backward` |
| `status` | enum | Có | `PROVED`, `UNKNOWN`, `TIMEOUT`, `OUT_OF_MEMORY` |
| `answers` | array | Có | Danh sách nghiệm duy nhất; rỗng nếu `UNKNOWN` hoặc lỗi giới hạn |
| `answers[].substitution` | object | Có | Ánh xạ biến truy vấn sang constant; ground query dùng `{}` |
| `answers[].proof_tree` | object | Có | Cây chứng minh cho nghiệm tương ứng |
| `answers[].used_facts` | string[] | Có | Các facts gốc được dùng; không lặp |
| `answers[].used_rules` | string[] | Có | Rule ID được dùng; không lặp |
| `execution.time_ms` | number | Có | Thời gian xử lý tính bằng mili-giây, không âm |
| `error.code` | string | Khi TIMEOUT/OOM | Mã lỗi máy đọc được |
| `error.message` | string | Khi TIMEOUT/OOM | Mô tả ngắn cho người dùng/log |

## 3. Trạng thái kết quả

| Status | Điều kiện sử dụng | `answers` | `error` |
|---|---|---|---|
| `PROVED` | Tìm được ít nhất một chứng minh | Có ít nhất một answer | Không có |
| `UNKNOWN` | Thuật toán kết thúc bình thường nhưng không tìm được chứng minh trong KB hiện tại | Mảng rỗng | Không có |
| `TIMEOUT` | Dừng do hết thời gian hoặc chạm giới hạn bước/độ sâu đã cấu hình | Mảng rỗng | Bắt buộc |
| `OUT_OF_MEMORY` | Dừng do chạm giới hạn bộ nhớ | Mảng rỗng | Bắt buộc |

Không dùng Closed World Assumption. `UNKNOWN` không có nghĩa là khẳng định phủ định hoặc chứng minh `FALSE`; nó chỉ nói rằng KB hiện tại không cung cấp chứng minh. `TIMEOUT`/`OUT_OF_MEMORY` là trạng thái dừng do tài nguyên, không được đổi thành `UNKNOWN`.

## 4. Answers và nhiều nghiệm

- Mỗi phần tử `answers[]` tương ứng với một substitution duy nhất cho các biến truy vấn.
- Query ground không có biến nên `substitution` là object rỗng `{}`.
- Với `Recommend(PC10, ?action)`, có thể trả nhiều phần tử answer, ví dụ `?action = RestartRouter` và `?action = CheckDNSSettings`, nếu mỗi nghiệm có chứng minh hợp lệ.
- Không nhân bản answer chỉ vì cùng substitution có nhiều đường suy luận. Giữ một proof tree đại diện trong output chuẩn; các provenance/trace khác (nếu engine hỗ trợ) được lưu riêng trong log.
- Thứ tự answers phải ổn định theo thứ tự duyệt rule/fact hoặc một quy tắc sắp xếp đã thống nhất để test có thể tái lập.

## 5. Proof tree

Mỗi node có:

- `goal`: atom đang được chứng minh, ở dạng mini-Horn.
- `source`: `FACT` hoặc `RULE`.
- `rule_id`: bắt buộc nếu `source = RULE`.
- `substitution`: phép thế tại node, nếu cần ghi.
- `children`: các subgoal của rule; leaf FACT có `children: []`.

Node `RULE` có một child cho từng atom trong body theo đúng thứ tự của rule. Node `FACT` phải là fact gốc trong KB. Proof tree của mỗi answer phải giải thích được substitution đã trả.

## 6. Used facts / used rules

`used_facts` và `used_rules` là danh sách ID/biểu thức tham chiếu duy nhất, phục vụ giải thích ngắn và audit. Ở giai đoạn dữ liệu hiện tại, facts đang được lưu dưới dạng chuỗi nên dùng chính biểu thức fact (ví dụ `NoInternet(PC10)`). Rules dùng `id` từ `rules.json` (ví dụ `R05`, `R06`, `R07`). Không tự sinh ID khác với dữ liệu chung.

## 7. Ví dụ thực tế

- Output nhiều nghiệm: `examples/thu/query_multiple_answers_proved.json`.
- Output UNKNOWN: `examples/thu/query_unknown.json`.
- Output TIMEOUT: `examples/thu/query_timeout.json`.

Các ví dụ trên phải validate theo `schemas/output.schema.json`. Đây là schema chung của nhóm, không phải một schema độc lập do TV3 tự định nghĩa, để TV1/TV2 không bị lệch hợp đồng.

## 8. Ranh giới Đợt 2 / Đợt 3

Đợt 2 chỉ chốt cấu trúc dữ liệu, status, ý nghĩa trường, quy tắc nhiều nghiệm và ví dụ JSON. Việc cài đặt `solve()`, tạo proof tree động, nối substitution và loop detection thuộc các nhiệm vụ Đợt 3/Đợt 4 của TV3, không nằm trong TV3-02.
