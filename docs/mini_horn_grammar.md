# TV2-02 — Đặc tả cú pháp mini-Horn

**Phụ trách:** Mạnh (TV2)  
**Giai đoạn:** Đợt 2 — Thiết kế  
**Phối hợp:** Trúc (TV1), Thư (TV3)

## 1. Phạm vi

Mini-Horn là cú pháp biểu diễn facts, definite Horn rules và queries cho P06 IT Helpdesk Rule-Based Agent. Đây là cú pháp con phục vụ đồ án, không phải Prolog đầy đủ. Parser nhận chuỗi `expression` trong các file JSON và chuyển thành model `Predicate` hoặc `Rule` trong bộ nhớ.

Cú pháp bắt buộc chỉ hỗ trợ predicate dương, phép hội `&`, phép kéo theo `=>`, biến, hằng và ngoặc đối số. Không hỗ trợ function symbols, phủ định, OR, lượng từ tường minh hoặc nhiều head trong một rule.

## 2. Quy ước từ vựng

| Token | Quy tắc | Ví dụ |
|---|---|---|
| Tên predicate | PascalCase, bắt đầu bằng chữ hoa; theo sau bởi `(` khi tạo atom | `NoInternet`, `Recommend` |
| Biến | Bắt đầu bằng `?`, phần tên theo sau gồm chữ cái, chữ số hoặc `_` | `?d`, `?ticket`, `?host_1` |
| Hằng định danh | Bắt đầu bằng chữ hoa; không có khoảng trắng | `PC01`, `RestartRouter`, `NetworkTeam` |
| Hằng chuỗi | Đặt trong dấu nháy kép; ký tự đặc biệt được escape kiểu JSON | `"Server-01"`, `"DNS Primary"` |
| Dấu ngoặc | `(` và `)` bao quanh danh sách đối số | `Ticket(T1, PC01)` |
| Dấu phân tách | `,` phân tách đối số | `NetworkTimeout(PC04, Server01)` |
| Phép hội | `&` nối các atom ở body rule | `A(?x) & B(?x)` |
| Kéo theo | `=>` phân tách body và head | `A(?x) => B(?x)` |

Khoảng trắng bên ngoài hằng chuỗi được bỏ qua. Tên predicate và tên biến được phân biệt theo vị trí và tiền tố: tên predicate đứng trước `(`; biến luôn bắt đầu bằng `?`. Tên biến phân biệt chữ hoa/chữ thường theo đúng chuỗi tên.

## 3. EBNF

```ebnf
query       = atom ;
fact        = ground_atom ;
rule        = atom , { "&" , atom } , "=>" , atom ;
atom        = predicate_name , "(" , term , { "," , term } , ")" ;
ground_atom = predicate_name , "(" , constant , { "," , constant } , ")" ;
term        = variable | constant ;
variable    = "?" , identifier ;
constant    = upper_identifier | quoted_string ;
predicate_name = upper_identifier ;
upper_identifier = uppercase_letter , { letter | digit | "_" } ;
identifier  = (letter | "_") , { letter | digit | "_" } ;
quoted_string = '"' , json_string_character , { json_string_character } , '"' ;
```

`atom` và `ground_atom` phải có ít nhất một đối số trong phiên bản hiện tại. Arity thực tế phải khớp với `data/knowledge_base/predicates.json`.

## 4. Các dạng biểu thức

### 4.1 Fact

Fact là một atom chỉ chứa constants, không chứa variables.

```text
NoInternet(PC01)
Ticket(T1, PC01)
NetworkTimeout(PC04, Server01)
```

### 4.2 Rule

Rule có một body không rỗng gồm một hoặc nhiều positive atoms nối bằng `&`, tiếp theo là đúng một positive head qua `=>`.

```text
NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d) => SuspectGatewayIssue(?d)
SuspectGatewayIssue(?d) & Ticket(?t, ?d) => Flag(?t, NetworkTeam)
```

### 4.3 Query

Query là một positive atom. Query có thể là ground query hoặc chứa một hay nhiều variables.

```text
SuspectGatewayIssue(PC01)
Recommend(PC10, ?action)
Flag(?ticket, NetworkTeam)
```

## 5. Ngữ nghĩa và ràng buộc hợp lệ

1. Fact phải là ground atom: mọi đối số đều là constants.
2. Rule phải thuộc definite Horn: body gồm positive atoms; head có đúng một positive atom.
3. Body rule không được rỗng; thứ tự các atom trong body được giữ lại để trace có tính tái lập.
4. Mọi variable xuất hiện ở head phải xuất hiện ở ít nhất một atom trong body (safe rule).
5. Arity của mỗi predicate phải khớp vocabulary ở `data/knowledge_base/predicates.json`.
6. Các đối số chỉ là variable hoặc constant; không hỗ trợ function term như `f(?x)`.
7. Query là một atom dương; truy vấn conjunction không thuộc mini-Horn interface hiện tại.
8. Cú pháp không chứa `!`, `~`, `not`, `|`, `OR`, `;` hoặc các phép toán khác ngoài `&` và `=>`.

## 6. Ví dụ hợp lệ / không hợp lệ

| Biểu thức | Phân loại | Lý do |
|---|---|---|
| `NoInternet(PC01)` | Hợp lệ | Fact ground, arity 1 |
| `NoInternet(?d)` | Hợp lệ khi là query | Có biến truy vấn |
| `NoInternet(?d) & WifiAssociated(?d) => SuspectGatewayIssue(?d)` | Hợp lệ | Definite Horn, head variable có trong body |
| `Recommend(PC10, ?action)` | Hợp lệ khi là query | Query có biến để lấy nhiều nghiệm |
| `NoInternet(?d)` | Không hợp lệ khi khai báo là fact | Fact không được chứa biến |
| `NoInternet(?d) => SuspectGatewayIssue(?x)` | Không hợp lệ | `?x` ở head không xuất hiện trong body |
| `NoInternet(PC01) => SuspectGatewayIssue(PC01) & RequireGatewayInspection(PC01)` | Không hợp lệ | Một rule không được có nhiều head |
| `NoInternet(PC01) | WifiAssociated(PC01) => SuspectGatewayIssue(PC01)` | Không hợp lệ | OR không được hỗ trợ |
| `NoInternet(PC01) & ~WifiAssociated(PC01) => SuspectGatewayIssue(PC01)` | Không hợp lệ | Phủ định không được hỗ trợ |
| `NoInternet(f(PC01))` | Không hợp lệ | Function symbol không được hỗ trợ |

Một expression có thể đúng cú pháp nhưng vẫn sai ngữ nghĩa, ví dụ `Ticket(T1)` sai arity nếu vocabulary định nghĩa `Ticket` có arity 2. Parser/validator cần tách lỗi cú pháp khỏi lỗi vocabulary/arity.

## 7. Hợp đồng với parser

- Đọc `facts[]` và `rules[].expression` từ JSON của TV1; không suy luận trực tiếp trên chuỗi.
- Fact sau parse trả về `Predicate(name, args)` và được validator xác nhận ground.
- Rule sau parse trả về `Rule(body, head)`; body là danh sách/tuple các `Predicate`, head là một `Predicate`.
- Query sau parse trả về một `Predicate`, có thể chứa variables.
- Lỗi parse cần có mã/lý do đủ để phân biệt: `UNEXPECTED_TOKEN`, `MISSING_DELIMITER`, `INVALID_TERM`, `INVALID_RULE_SHAPE`, `UNSAFE_RULE`, `UNKNOWN_PREDICATE`, `ARITY_MISMATCH`.
- `schemas/horn_ast.schema.json` mô tả cấu trúc AST đã parse; việc kiểm tra safe rule và arity là bước semantic validation riêng.

## 8. File liên quan

- Ghi chú TV2-01: `docs/tv2_syntax_algorithm_notes.md`.
- Grammar và ngữ nghĩa: `docs/mini_horn_grammar.md`.
- Model Term/Predicate/Rule: `docs/term_predicate_rule_design.md`.
- Schema AST: `schemas/horn_ast.schema.json`.
- Test cases cho grammar/model: `tests/test_tv2_components.py`.
- Vocabulary/rules/facts chuẩn dùng chung: `data/knowledge_base/`.
