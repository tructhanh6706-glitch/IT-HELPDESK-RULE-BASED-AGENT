# TV2-01 — Ghi chú cú pháp và thuật toán logic

**Phụ trách:** TV2 — Minh Anh (Mạnh)  
**Phối hợp:** TV1 — mô hình và Knowledge Base; TV3 — Backward Chaining/SLD

## Mục tiêu và phạm vi

Hệ thống dùng một tập con của First-Order Logic gồm definite Horn clauses.
Parser chuyển biểu thức thành model dùng chung, sau đó thuật toán làm việc trên
`Predicate`, `Rule` và `Substitution`, không suy luận trên chuỗi văn bản.

## Model logic

- `Term` gồm `Variable` hoặc `Constant`.
- Biến có tên bắt đầu bằng `?`, ví dụ `?device`.
- Hằng định danh bắt đầu bằng chữ hoa, ví dụ `PC01`; hằng có dấu cách hoặc ký
  tự đặc biệt dùng chuỗi JSON có dấu nháy kép, ví dụ `"DNS primary"`.
- `Predicate(name, args)` có tên và danh sách có thứ tự các term. Arity được
  kiểm tra theo vocabulary dùng chung.
- `Rule(body, head)` có body là hội không rỗng của các predicate dương và đúng
  một predicate dương ở head.
- Fact là predicate ground; query là một predicate dương, có thể có biến.

## Cú pháp được hỗ trợ

```text
fact:  NoInternet(PC01)
rule:  NoInternet(?d) & WifiAssociated(?d) => SuspectGatewayIssue(?d)
query: Recommend(PC01, ?action)
```

`&` nối các premise trong body; `=>` phân tách body và head; dấu ngoặc bao
quanh đối số và dấu phẩy phân tách đối số. Khoảng trắng ngoài chuỗi được bỏ qua.
Chi tiết EBNF và bảng ví dụ hợp lệ/không hợp lệ nằm trong
[`mini_horn_grammar.md`](mini_horn_grammar.md).

Không hỗ trợ function symbols, phủ định, OR, lượng từ viết tường minh, query
conjunction, predicate không có đối số, body rỗng hoặc nhiều head. Mọi biến ở
head phải xuất hiện trong body để rule an toàn và chỉ sinh ground facts.

## Ghi chú thuật toán

### Unification và MGU

Hai term chỉ hợp nhất nếu giống nhau, có biến có thể được gán nhất quán, hoặc
cả hai là cùng một hằng. Hai predicate cần cùng tên và arity trước khi hợp
nhất từng cặp đối số. Kết quả là phép thế chuẩn hóa (MGU); xung đột hằng, tên
predicate hoặc arity trả về thất bại. Vì term hiện tại chỉ có biến/hằng phẳng,
không có cấu trúc lồng nhau để kiểm tra occurs-check; cần bổ sung nếu grammar
sau này cho phép function terms.

### Substitution

Phép thế ánh xạ tên biến sang term, được áp dụng nhất quán lên term, predicate,
rule và query. Khi nối các bước suy luận, phép thế mới được hợp thành vào phép
thế tích lũy để mọi biến được giải về giá trị cuối.

### Standardize-apart

Mỗi lần dùng rule phải đổi biến rule sang tên mới để không đụng biến ở query
hoặc nhánh suy luận khác. Helper chung nằm tại `core/standardize.py`; BC và FC
dùng cùng logic.

### Forward Chaining

FC ghép body rules với các ground facts bằng unification/substitution, áp dụng
phép thế lên head, chỉ thêm ground fact mới rồi lặp đến fixpoint. Tập facts
ngăn kết luận trùng; provenance giữ rule và premise của từng chứng minh. Do
grammar không có function symbols và rule an toàn, closure trên miền constants
hữu hạn cũng hữu hạn.

## Hợp đồng tích hợp đã kiểm tra

- Vocabulary và arity lấy từ `data/knowledge_base/predicates.json`.
- Facts/rules are loaded by `src/services/knowledge_base_service.py` through the shared parser.
- Parser đã được chạy trên facts, queries và `additional_rules` của 12 scenarios.
- API và ownership dùng chung được ghi trong [`interface_contract.md`](interface_contract.md).

Các lựa chọn trên giữ đúng schema và dữ liệu hiện có; mọi mở rộng như phủ định,
function terms hoặc conjunction query cần được nhóm thống nhất trước khi đổi
grammar, AST hoặc interface.
