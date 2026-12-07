# TV2-03 — Thiết kế Term / Predicate / Rule

**Phụ trách:** Mạnh (TV2)  
**Phối hợp:** Trúc (TV1)  
**Trạng thái đề xuất:** Chờ review interface trước khi triển khai ở Đợt 3.

## 1. Mục tiêu thiết kế

Chốt một bộ model duy nhất để parser, Knowledge Base, Forward Chaining và Backward Chaining cùng sử dụng. Thiết kế phải tương thích với vocabulary và rules hiện tại của TV1; không tạo model riêng trong từng module.

## 2. Term

`Term` là kiểu tổng hợp gồm đúng hai dạng:

| Dạng | Trường | Ý nghĩa | Ví dụ |
|---|---|---|---|
| `Variable` | `name: str` | Biến logic, tên bắt đầu bằng `?` | `?d`, `?ticket` |
| `Constant` | `value: str` | Giá trị cố định, không thay đổi khi unify | `PC01`, `NetworkTeam`, `Server01` |

Không có `FunctionTerm` trong phạm vi P06 bắt buộc. Ví dụ `f(?d)` phải bị từ chối. Hằng chuỗi có dấu nháy được parser giải mã thành giá trị chuỗi; dấu nháy không nằm trong `Constant.value`.

## 3. Predicate

Cấu trúc đề xuất:

```text
Predicate
- name: str
- args: tuple[Term, ...]
```

Các bất biến:

- `name` không rỗng và phải có trong vocabulary khi đưa vào KB.
- `args` là tuple/list có thứ tự ổn định.
- `len(args)` phải bằng arity được khai báo cho predicate.
- Hai Predicate bằng nhau khi cùng `name`, cùng số lượng đối số và từng Term tương ứng bằng nhau.
- Predicate ground khi tất cả đối số đều là `Constant`.

Ví dụ model:

```json
{
  "kind": "predicate",
  "name": "Ticket",
  "args": [
    {"kind": "constant", "value": "T1"},
    {"kind": "constant", "value": "PC01"}
  ]
}
```

Predicate chứa biến:

```json
{
  "kind": "predicate",
  "name": "Recommend",
  "args": [
    {"kind": "constant", "value": "PC10"},
    {"kind": "variable", "name": "?action"}
  ]
}
```

## 4. Rule

Cấu trúc đề xuất:

```text
Rule
- body: list[Predicate]
- head: Predicate
- rule_id: str (metadata tùy chọn khi nạp từ JSON)
```

`rule_id` là metadata để trace, không tham gia ngữ nghĩa logic và không thay thế hai trường `body`/`head` trong model lõi.

Các bất biến:

1. `body` phải có ít nhất một Predicate.
2. `head` là đúng một Predicate dương.
3. Rule không biểu diễn phủ định, disjunction hoặc nhiều head.
4. Tập biến ở `head` phải là tập con của tập biến trong `body`.
5. Mọi Predicate trong body/head phải được kiểm tra tên và arity với vocabulary.

Ví dụ parse từ `R01`:

```text
NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)
    => SuspectGatewayIssue(?d)
```

AST rút gọn:

```json
{
  "kind": "rule",
  "body": [
    {"kind": "predicate", "name": "NoInternet", "args": [{"kind": "variable", "name": "?d"}]},
    {"kind": "predicate", "name": "WifiAssociated", "args": [{"kind": "variable", "name": "?d"}]},
    {"kind": "predicate", "name": "GatewayUnreachable", "args": [{"kind": "variable", "name": "?d"}]}
  ],
  "head": {
    "kind": "predicate",
    "name": "SuspectGatewayIssue",
    "args": [{"kind": "variable", "name": "?d"}]
  }
}
```

## 5. Interface Python đề xuất

Đây là hợp đồng thiết kế. Các model tương ứng hiện được triển khai trong `core/term.py`, `core/predicate.py` và `core/rule.py`:

```python
@dataclass(frozen=True)
class Variable:
    name: str  # must start with '?'

@dataclass(frozen=True)
class Constant:
    value: str

Term = Variable | Constant

@dataclass(frozen=True)
class Predicate:
    name: str
    args: tuple[Term, ...]

@dataclass
class Rule:
    body: list[Predicate]
    head: Predicate
    rule_id: str | None = None
```

`Rule.body` dùng `list[Predicate]` để khớp sheet Kiến trúc Interface của workbook; không đặt `frozen=True` cho Rule do body là list và quy ước không mutate body sau khi tạo. `Predicate.args` dùng tuple để có equality/hash ổn định; nếu parser trả list, chuyển sang tuple tại ranh giới model. Nếu nhóm sử dụng Python dưới 3.10, thay union `|` bằng `typing.Union` và `str | None` bằng `Optional[str]`; không đổi tên trường hoặc ý nghĩa trường.

## 6. Quy ước equality / hashing

- Các model Term và Predicate nên immutable (ví dụ `frozen=True`) để có thể so sánh/hash ổn định. `Rule.body` theo hợp đồng tích hợp là `list[Predicate]`, vì vậy Rule không nên được dùng trực tiếp làm key của set/dictionary; nếu cần khóa, tạo canonical key từ body và head.
- `Variable` so sánh theo `name`; `Constant` so sánh theo `value`.
- `Predicate` so sánh theo `(name, args)`; không tính metadata ngoài logic.
- `Rule` so sánh cấu trúc theo thứ tự `(body, head)`; `rule_id` là metadata. Do `body` là list theo interface tích hợp, không yêu cầu hash cho Rule.
- Canonical key gợi ý của Predicate: tên predicate cộng danh sách Term đã chuẩn hóa. Không dựa vào chuỗi hiển thị có khoảng trắng tùy ý.

## 7. Tách trách nhiệm module

| Module | Trách nhiệm | Không nên làm |
|---|---|---|
| `core/term.py` (đề xuất) | Variable, Constant, Term | Parse chuỗi mini-Horn |
| `core/predicate.py` | Predicate, arity/equality/hash | Chạy suy luận |
| `core/rule.py` | Rule, kiểm tra body/head ở mức cấu trúc | Parse JSON trực tiếp |
| `core/knowledge_base.py` | Lưu ground facts, rules, vocabulary; kiểm tra duplicate | Tự viết parser/unifier riêng |
| `parser/parser.py` | Chuỗi → model | Chạy FC/BC |
| `core/unification.py` | Hợp nhất Term/Predicate và trả substitution | Đọc file JSON |

Tên file `core/term.py` là đề xuất bổ sung để tách Term; nếu nhóm muốn gộp Variable/Constant vào module khác thì cần thống nhất trước khi code, nhưng giữ nguyên contract loại dữ liệu.

## 8. Bàn giao và phụ thuộc

- TV1 cung cấp vocabulary tại `data/knowledge_base/predicates.json`; arity và argument types lấy từ đây.
- TV1 cung cấp rules tại `data/knowledge_base/rules.json`; parser đọc trường `expression`.
- TV3 sử dụng cùng `Predicate` và `Substitution` khi thiết kế BC/SLD.
- Schema AST: `schemas/horn_ast.schema.json`.
- Ví dụ và kiểm thử hợp lệ/sai: `tests/test_tv2_components.py`.
