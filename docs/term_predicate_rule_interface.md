# TV2-03 — ĐẶC TẢ KỸ THUẬT INTERFACE TERM / PREDICATE / RULE

**Dự án:** P06 – IT Helpdesk Rule-Based Agent  
**Phụ trách thiết kế:** Mạnh (TV2)  
**Phối hợp:** Trúc (TV1)  
**Đối tượng sử dụng:** TV1, TV2, TV3  
**Trạng thái:** Chờ review interface trước khi triển khai Đợt 3  
**Phiên bản:** 1.0

---

## 1. Mục đích và phạm vi

Tài liệu này xác định hợp đồng dữ liệu (Data Interface Contract) thống nhất cho ba thành phần cốt lõi của hệ thống suy luận logic:

- Term: Biểu diễn biến logic và hằng logic.
- Predicate: Biểu diễn mệnh đề logic với tên và danh sách đối số.
- Rule: Biểu diễn luật Horn gồm tập điều kiện và một kết luận.

Mục tiêu là bảo đảm Parser, Knowledge Base (KB), Forward Chaining (FC) và Backward Chaining (BC) sử dụng chung một bộ model, tránh tình trạng mỗi module tự định nghĩa kiểu dữ liệu riêng.

### 1.1. Nguyên tắc thiết kế

1. Mỗi loại dữ liệu chỉ có một định nghĩa thống nhất trong thư mục `core/`.
2. Các module giao tiếp thông qua model đã được chuẩn hóa.
3. Không tạo thêm model tương đương trong Parser, FC hoặc BC.
4. Việc kiểm tra vocabulary và arity phải thống nhất với dữ liệu do TV1 cung cấp.
5. Model phải hỗ trợ equality và hashing ổn định khi sử dụng trong quá trình suy luận.
6. Giữ khả năng mở rộng nhưng không bổ sung các cấu trúc logic ngoài phạm vi P06 bắt buộc.

### 1.2. Phạm vi hỗ trợ

Hệ thống hỗ trợ:

- Biến logic.
- Hằng logic.
- Predicate có số lượng đối số xác định.
- Horn Rule với một head và ít nhất một body predicate.
- Unification giữa Term và Predicate.
- Substitution trong quá trình suy luận.

Không thuộc phạm vi bắt buộc:

- Function Term.
- Predicate phủ định.
- Disjunction.
- Rule có nhiều head.
- Rule có body rỗng.

---

## 2. Đặc tả Term

### 2.1. Khái niệm

`Term` là thành phần cơ bản biểu diễn một đối số trong Predicate.

Term chỉ bao gồm hai loại:

| Loại | Thuộc tính | Kiểu dữ liệu | Ý nghĩa |
|---|---|---|---|
| Variable | `name` | `str` | Biến logic |
| Constant | `value` | `str` | Giá trị cố định |

### 2.2. Variable

Variable biểu diễn một biến logic chưa được xác định giá trị cụ thể.

Quy định:

- Tên biến phải là chuỗi không rỗng.
- Tên biến phải bắt đầu bằng ký tự `?`.
- Hai Variable bằng nhau khi có cùng `name`.
- Variable có thể được thay thế bằng Constant hoặc Term khác thông qua Unification.

Ví dụ:

```python
Variable("?d")
Variable("?ticket")
Variable("?action")
```

Các trường hợp không hợp lệ:

```python
Variable("d")
Variable("")
Variable("ticket")
```

### 2.3. Constant

Constant biểu diễn giá trị cố định trong hệ thống.

Quy định:

- Giá trị phải là chuỗi không rỗng.
- Constant không thay đổi giá trị trong quá trình Unification.
- Hai Constant bằng nhau khi có cùng `value`.
- Không chứa dấu nháy bao quanh nếu giá trị được parser giải mã từ chuỗi có dấu nháy.

Ví dụ:

```python
Constant("PC01")
Constant("NetworkTeam")
Constant("Server01")
Constant("T1")
```

### 2.4. Function Term

P06 không bắt buộc hỗ trợ Function Term.

Ví dụ sau phải bị từ chối:

```text
f(?d)
```

Parser không được tự động chuyển Function Term thành Constant hoặc Variable.

### 2.5. Python Interface

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Variable:
    name: str

@dataclass(frozen=True)
class Constant:
    value: str

Term = Variable | Constant
```

**Lưu ý:** Cần kiểm tra điều kiện hợp lệ của `name` và `value` tại constructor hoặc validation boundary để tránh tạo model không hợp lệ.

---

## 3. Đặc tả Predicate

### 3.1. Khái niệm

Predicate biểu diễn một mệnh đề logic gồm:

- Tên Predicate.
- Danh sách Term làm đối số.

Cấu trúc:

```python
@dataclass(frozen=True)
class Predicate:
    name: str
    args: tuple[Term, ...]
```

### 3.2. Các thuộc tính

| Thuộc tính | Kiểu dữ liệu | Mô tả |
|---|---|---|
| `name` | `str` | Tên Predicate |
| `args` | `tuple[Term, ...]` | Danh sách đối số có thứ tự |

### 3.3. Quy tắc validation

Một Predicate hợp lệ phải đáp ứng:

1. `name` không được rỗng.
2. Mọi Term trong `args` phải thuộc Variable hoặc Constant.
3. Thứ tự đối số phải được bảo toàn.
4. Số lượng đối số phải khớp arity được khai báo trong vocabulary khi đưa Predicate vào KB hoặc thực hiện kiểm tra semantic.
5. Không tự ý thay đổi thứ tự đối số trong quá trình chuyển đổi dữ liệu.

Arity là số lượng đối số của một Predicate.

Ví dụ:

```text
Ticket(?ticket, ?device)
```

Có arity bằng 2.

### 3.4. Predicate Ground

Predicate được gọi là Ground Predicate khi toàn bộ đối số đều là Constant.

Ví dụ:

```python
Predicate(
    name="Ticket",
    args=(
        Constant("T1"),
        Constant("PC01")
    )
)
```

Predicate chứa biến:

```python
Predicate(
    name="Recommend",
    args=(
        Constant("PC10"),
        Variable("?action")
    )
)
```

Predicate thứ hai không phải Ground Predicate.

### 3.5. Equality và Hashing

Hai Predicate bằng nhau khi:

- Có cùng tên.
- Có cùng số lượng đối số.
- Các Term tại từng vị trí tương ứng bằng nhau.

Ví dụ:

```python
Predicate("Ticket", (Constant("T1"), Constant("PC01")))
```

bằng:

```python
Predicate("Ticket", (Constant("T1"), Constant("PC01")))
```

Nhưng không bằng:

```python
Predicate("Ticket", (Constant("PC01"), Constant("T1")))
```

Do Predicate sử dụng `frozen=True` và `args` là tuple, model có thể được sử dụng làm phần tử của Set hoặc Key của Dictionary.

---

## 4. Đặc tả Rule

### 4.1. Khái niệm

Rule là một luật Horn gồm:

- Body: Tập hợp các điều kiện.
- Head: Kết luận được suy ra khi các điều kiện trong Body thỏa mãn.
- Rule ID: Metadata phục vụ nhận diện và truy vết.

Biểu diễn tổng quát:

```text
Predicate_1 & Predicate_2 & ... & Predicate_n
    => Head
```

### 4.2. Python Interface

```python
from dataclasses import dataclass

@dataclass
class Rule:
    body: list[Predicate]
    head: Predicate
    rule_id: str | None = None
```

`Rule.body` sử dụng `list[Predicate]` để tương thích với sheet Kiến trúc Interface của workbook.

Không sử dụng `frozen=True` cho Rule.

Quy ước: Không mutate `body` sau khi Rule được khởi tạo. Nếu cần thay đổi cấu trúc Rule, tạo một Rule mới.

### 4.3. Các quy tắc validation

Rule hợp lệ phải đáp ứng:

| STT | Điều kiện | Mô tả |
|---|---|---|
| 1 | Body không rỗng | Phải có ít nhất một Predicate |
| 2 | Head tồn tại | Chỉ có một Predicate dương |
| 3 | Không phủ định | Không hỗ trợ Negation |
| 4 | Không Disjunction | Không sử dụng OR trong Body |
| 5 | Một Head | Không hỗ trợ nhiều kết luận trong cùng Rule |
| 6 | Head Variable Safety | Mọi biến trong Head phải xuất hiện trong Body |
| 7 | Vocabulary | Tất cả Predicate phải có trong vocabulary |
| 8 | Arity | Số lượng đối số phải khớp khai báo |

### 4.4. Head Variable Safety

Tập biến xuất hiện trong Head phải là tập con của tập biến xuất hiện trong Body.

Công thức:

```text
Variables(Head) ⊆ Variables(Body)
```

Ví dụ hợp lệ:

```text
NoInternet(?d) & WifiAssociated(?d)
    => SuspectNetworkIssue(?d)
```

Ví dụ không hợp lệ:

```text
NoInternet(?d)
    => Recommend(?d, ?action)
```

Vì `?action` chỉ xuất hiện trong Head mà không được xác định trong Body.

### 4.5. Rule ID

`rule_id` là metadata tùy chọn.

Mục đích:

- Nhận diện Rule.
- Trace nguồn gốc Rule.
- Hỗ trợ debug.
- Liên kết với Rule trong JSON.
- Hỗ trợ ghi nhận quá trình suy luận.

`rule_id` không tham gia ngữ nghĩa logic và không thay thế `body` hoặc `head`.

---

## 5. Ví dụ chuẩn hóa Rule R01

### 5.1. Biểu diễn logic

```text
NoInternet(?d)
& WifiAssociated(?d)
& GatewayUnreachable(?d)
    => SuspectGatewayIssue(?d)
```

### 5.2. AST rút gọn

```json
{
  "kind": "rule",
  "body": [
    {
      "kind": "predicate",
      "name": "NoInternet",
      "args": [
        {"kind": "variable", "name": "?d"}
      ]
    },
    {
      "kind": "predicate",
      "name": "WifiAssociated",
      "args": [
        {"kind": "variable", "name": "?d"}
      ]
    },
    {
      "kind": "predicate",
      "name": "GatewayUnreachable",
      "args": [
        {"kind": "variable", "name": "?d"}
      ]
    }
  ],
  "head": {
    "kind": "predicate",
    "name": "SuspectGatewayIssue",
    "args": [
      {"kind": "variable", "name": "?d"}
    ]
  }
}
```

### 5.3. Python Model

```python
rule = Rule(
    rule_id="R01",
    body=[
        Predicate("NoInternet", (Variable("?d"),)),
        Predicate("WifiAssociated", (Variable("?d"),)),
        Predicate("GatewayUnreachable", (Variable("?d"),))
    ],
    head=Predicate(
        "SuspectGatewayIssue",
        (Variable("?d"),)
    )
)
```

---

## 6. Quy ước Equality và Hashing

### 6.1. Term

| Model | Equality | Hashing |
|---|---|---|
| Variable | Theo `name` | Theo `name` |
| Constant | Theo `value` | Theo `value` |

Term phải immutable.

### 6.2. Predicate

Equality dựa trên:

```text
(name, args)
```

Hashing dựa trên cùng cấu trúc.

Không tính các metadata bên ngoài ngữ nghĩa Predicate.

### 6.3. Rule

Equality cấu trúc dựa trên:

```text
(body, head)
```

`rule_id` không tham gia equality logic.

Do `body` là list, Rule không yêu cầu hỗ trợ hashing và không được sử dụng trực tiếp làm Set element hoặc Dictionary key.

Nếu cần khóa định danh Rule, sử dụng canonical key được tạo từ Body và Head.

### 6.4. Canonical Key

Canonical key phải được xây dựng từ cấu trúc model thay vì phụ thuộc vào chuỗi hiển thị có khoảng trắng tùy ý.

Ví dụ:

```python
def predicate_key(predicate: Predicate):
    return (
        predicate.name,
        tuple(
            ("variable", term.name)
            if isinstance(term, Variable)
            else ("constant", term.value)
            for term in predicate.args
        )
    )
```

Cách này giúp phân biệt Variable và Constant ngay cả khi chúng có nội dung chuỗi tương tự.

---

## 7. Phân chia trách nhiệm Module

| Module | Trách nhiệm | Không được thực hiện |
|---|---|---|
| `core/term.py` | Định nghĩa Variable, Constant, Term | Parse chuỗi Horn |
| `core/predicate.py` | Định nghĩa Predicate, equality, hashing và kiểm tra cấu trúc | Chạy suy luận |
| `core/rule.py` | Định nghĩa Rule và validation cấu trúc Body/Head | Parse JSON trực tiếp |
| `core/knowledge_base.py` | Quản lý Facts, Rules, Vocabulary, kiểm tra duplicate | Tự triển khai parser hoặc unifier riêng |
| `parser/parser.py` | Chuyển chuỗi đầu vào thành model | Chạy FC/BC |
| `core/unification.py` | Unification giữa Term/Predicate và trả về Substitution | Đọc trực tiếp file JSON |
| FC module | Suy luận tiến từ Facts và Rules | Tạo model Predicate riêng |
| BC module | Truy vấn mục tiêu và suy luận ngược | Tạo model Predicate riêng |

### 7.1. Nguyên tắc tích hợp

- Parser phải trả về đúng model được định nghĩa trong `core/`.
- KB phải sử dụng chung model Predicate và Rule.
- FC và BC phải nhận và trả về model thống nhất.
- Không chuyển đổi qua các class tương đương nếu không có lý do kỹ thuật được thống nhất.
- Các phép chuyển đổi JSON chỉ được thực hiện tại tầng Parser hoặc tầng serialization tương ứng.

---

## 8. Phụ thuộc dữ liệu và hợp đồng giữa các thành viên

### 8.1. TV1 — Vocabulary và Rules

TV1 cung cấp:

**Vocabulary:**

```text
data/knowledge_base/predicates.json
```

Chứa thông tin:

- Tên Predicate.
- Arity.
- Argument types.
- Các thông tin mô tả cần thiết.

**Rules:**

```text
data/knowledge_base/rules.json
```

Parser sử dụng trường `expression` để chuyển đổi biểu diễn luật thành Rule model.

TV1 chịu trách nhiệm bảo đảm vocabulary và rules tương thích với cấu trúc model đã thống nhất.

### 8.2. TV2 — Model và Unification

TV2 chịu trách nhiệm:

- Xây dựng Term, Predicate và Rule.
- Triển khai validation.
- Triển khai Unification.
- Xây dựng và kiểm thử các model dùng chung.
- Phối hợp tích hợp với Parser và KB.

### 8.3. TV3 — Backward Chaining

TV3 sử dụng:

- Predicate model chung.
- Term model chung.
- Substitution từ Unification.
- Rule model chung.

BC không được tự định nghĩa một Predicate hoặc Term khác với model của TV2.

### 8.4. Schema và Test

Các tài nguyên dùng chung:

| Tài nguyên | Đường dẫn | Mục đích |
|---|---|---|
| AST Schema | `schemas/horn_ast.schema.json` | Chuẩn hóa cấu trúc AST |
| Component Tests | `tests/unit/test_component_contracts.py` | Kiểm thử Term, Predicate, Rule |
| Predicate Vocabulary | `data/knowledge_base/predicates.json` | Kiểm tra tên và arity |
| Rule Data | `data/knowledge_base/rules.json` | Kiểm tra khả năng parse Rule |

---

## 9. Tiêu chí kiểm thử và nghiệm thu

Các model chỉ được xem là đạt yêu cầu khi đáp ứng các tiêu chí sau.

### 9.1. Term

- [ ] Khởi tạo Variable với tên hợp lệ.
- [ ] Từ chối Variable không bắt đầu bằng `?`.
- [ ] Khởi tạo Constant với giá trị hợp lệ.
- [ ] Từ chối Constant rỗng.
- [ ] Equality của Variable hoạt động đúng.
- [ ] Equality của Constant hoạt động đúng.
- [ ] Hashing ổn định.
- [ ] Không cho phép thay đổi thuộc tính sau khi khởi tạo.

### 9.2. Predicate

- [ ] Khởi tạo Predicate hợp lệ.
- [ ] Từ chối tên Predicate rỗng.
- [ ] Bảo toàn thứ tự đối số.
- [ ] Kiểm tra arity với vocabulary.
- [ ] Phân biệt Ground Predicate và Predicate chứa Variable.
- [ ] Equality hoạt động đúng.
- [ ] Hashing hoạt động đúng.
- [ ] Không cho phép thay đổi thuộc tính sau khi khởi tạo.

### 9.3. Rule

- [ ] Khởi tạo Rule với Body hợp lệ.
- [ ] Từ chối Body rỗng.
- [ ] Chỉ cho phép một Head Predicate.
- [ ] Kiểm tra Head Variable Safety.
- [ ] Kiểm tra tên và arity của các Predicate.
- [ ] Hỗ trợ `rule_id` tùy chọn.
- [ ] Không sử dụng Rule làm Hash Key.
- [ ] Equality không phụ thuộc `rule_id`.

### 9.4. Tích hợp

- [ ] Parser trả về đúng model dùng chung.
- [ ] KB nhận và lưu được Ground Facts.
- [ ] KB kiểm tra được Vocabulary và Arity.
- [ ] FC sử dụng cùng Predicate và Rule.
- [ ] BC sử dụng cùng Predicate và Substitution.
- [ ] Không xuất hiện model trùng lặp giữa các module.
- [ ] AST tương thích với schema đã thống nhất.

---

## 10. Quyết định kỹ thuật cần chốt trước khi triển khai

| STT | Nội dung | Quyết định đề xuất |
|---|---|---|
| 1 | Vị trí định nghĩa Term | `core/term.py` |
| 2 | Variable và Constant | Hai dataclass riêng |
| 3 | Predicate args | `tuple[Term, ...]` |
| 4 | Rule body | `list[Predicate]` |
| 5 | Rule head | Một Predicate |
| 6 | Rule ID | Metadata tùy chọn |
| 7 | Term và Predicate | Immutable |
| 8 | Rule | Không frozen |
| 9 | Function Term | Không hỗ trợ |
| 10 | Vocabulary validation | Đối chiếu dữ liệu TV1 |
| 11 | Parser output | Model thống nhất trong `core/` |
| 12 | Schema AST | `schemas/horn_ast.schema.json` |

---

## 11. Kết luận

Bộ model Term / Predicate / Rule là hợp đồng dữ liệu chung của hệ thống P06.

Việc thống nhất interface trước khi triển khai giúp:

- Giảm trùng lặp code giữa các module.
- Đảm bảo Parser, KB, FC và BC tương thích.
- Hạn chế lỗi chuyển đổi dữ liệu khi tích hợp.
- Dễ dàng kiểm thử và truy vết quá trình suy luận.
- Tạo nền tảng cho việc mở rộng hệ thống sau này.

**Điều kiện chuyển sang triển khai Đợt 3:**

1. TV1 xác nhận Vocabulary và Rules tương thích với interface.
2. TV2 hoàn thiện model và kiểm thử component.
3. TV3 xác nhận khả năng sử dụng chung model trong BC/SLD.
4. Nhóm thống nhất schema AST và các quy ước validation.

Sau khi các bên xác nhận, tài liệu này được sử dụng làm căn cứ triển khai và review các module liên quan.