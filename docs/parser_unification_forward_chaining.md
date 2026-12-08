# TV2 (Mạnh) - Tài liệu module Parser, Unification và Forward Chaining

## 1. Phạm vi phụ trách

TV2 phụ trách mini-Horn grammar/parser, Term/Predicate/Rule, substitution, MGU, standardize-apart và Forward Chaining (FC). Trong tích hợp, TV2 cung cấp Predicate/Rule và unify dùng chung cho cả FC lẫn BC; không tạo hai bản unification riêng.

## 2. Cú pháp mini-Horn

Quy ước của project: biến bắt đầu bằng `?`; hằng là tên viết hoa hoặc chuỗi đặt trong dấu nháy; predicate viết PascalCase; `&` nối các premise; `=>` phân tách body và head. Rule là definite Horn clause, có một head dương và có thể có nhiều premise dương. Facts phải ground; function symbols và phủ định logic không thuộc phạm vi phiên bản này.

```ebnf
fact        = predicate ;
query       = predicate ;
rule        = predicate, { "&", predicate }, "=>", predicate ;
predicate   = identifier, "(", term, { ",", term }, ")" ;
term        = variable | constant ;
variable    = "?", identifier ;
constant    = identifier | quoted_string ;
```

Ví dụ:

```text
NoInternet(PC01)
NoInternet(?device) & DNSLookupFailed(?device) => RequireDNSCheck(?device)
Recommend(PC10, ?action)
```

## 3. Mô hình dữ liệu và parser

`Term` có hai kiểu bất biến: `Variable(name)` và `Constant(value)`. `Predicate(name, args)` lưu tên cùng tuple đối số, có equality/hash theo cấu trúc và arity. `Rule(body, head)` lưu danh sách premise và một head. Lexer nhận diện identifier, quoted constant, variable, dấu ngoặc, dấu phẩy, `&` và `=>`. Parser tạo model; validator kiểm tra tên predicate, arity, fact ground, rule safety và vocabulary.

Ví dụ rule R01 được parse thành ba premise: `NoInternet(?d)`, `WifiAssociated(?d)`, `GatewayUnreachable(?d)` và head `SuspectGatewayIssue(?d)`. Fact có biến hoặc rule có biến ở head nhưng không xuất hiện trong body bị từ chối.

## 4. Unification và substitution

Unification tìm phép thế tổng quát nhất (MGU) làm hai term/predicate bằng nhau. Với hai predicate, tên và arity phải giống nhau trước khi so từng cặp term. Nếu biến gặp hằng, tạo binding; nếu hai hằng khác nhau, thất bại. Bản mini-Horn không có function symbol nên occurs-check ở tầng term chỉ cần ngăn biến tự tham chiếu.

```text
UNIFY(x, y, theta):
  thay x, y qua theta
  nếu x = y: trả theta
  nếu x là biến: mở rộng theta[x := y]
  nếu y là biến: mở rộng theta[y := x]
  nếu cả hai là hằng bằng nhau: trả theta
  ngược lại: thất bại
```

`Substitution.apply` áp dụng phép thế lên term/predicate/rule; `compose` hợp thành phép thế từ các bước suy luận và chuẩn hóa chuỗi binding. `standardize_apart` tạo tên biến mới cho mỗi lần áp dụng rule, tránh capture giữa các nhánh và giữa rule với query.

Ví dụ: `unify(?device, PC01)` trả `θ = {?device ↦ PC01}`. `unify(Owner(PC01), Owner(PC02))` thất bại vì hai hằng khác nhau.

## 5. Forward Chaining

FC là suy luận hướng dữ liệu: bắt đầu với facts; ở mỗi vòng, tìm substitution làm mọi premise của một rule khớp facts hiện có; áp dụng substitution lên head; chỉ thêm head nếu là ground fact mới. Dừng tại fixpoint khi một vòng không thêm fact.

```text
FORWARD-CHAIN(KB):
  closure := set(KB.facts)
  repeat:
    new_facts := empty set
    for each rule in KB.rules:
      for each theta satisfying every premise in closure:
        candidate := theta(rule.head)
        if candidate is ground and candidate not in closure:
          add candidate to new_facts
          record provenance(rule, premises, theta)
    closure := closure union new_facts
  until new_facts is empty
  return closure, provenance, metrics
```

Một fact chỉ xuất hiện một lần trong closure. Nếu nhiều rule cùng suy ra một fact, closure không nhân đôi fact nhưng provenance có thể lưu nhiều derivation. Với KB của project: 62 facts ban đầu, 20 rules, FC đạt closure 104 facts, gồm 42 fact mới, sau 4 vòng lặp.

## 6. Độ phức tạp và giới hạn

Chi phí phụ thuộc số rule, số premise mỗi rule, số facts phù hợp với từng predicate và số substitution phát sinh. Trong cách cài đặt hiện tại, mỗi premise có thể rà qua tập facts cùng predicate; do đó một ước lượng thô cho một lần quét là tổng số rule-premise nhân số candidate fact tương ứng, lặp qua các vòng cho đến fixpoint. Không tuyên bố một cận tiệm cận chặt chung cho mọi dữ liệu vì số substitution phụ thuộc phân bố facts và cấu trúc rule.

Giới hạn: chỉ definite Horn clauses dương; không có phủ định mặc định, function symbols, xác suất hay học luật tự động. FC vật chất hóa closure nên có thể tốn bộ nhớ hơn truy vấn đích BC khi KB lớn. `rule_activations`, `attempted_unifications`, `derived_facts` và `iterations` được dùng để giải thích chi phí thực nghiệm.

## 7. Demo và vị trí file

- Grammar/parser: `parser/lexer.py`, `parser/parser.py`, `parser/validator.py`.
- Term/Predicate/Rule: `core/term.py`, `core/predicate.py`, `core/rule.py`.
- MGU/substitution: `core/unification.py`, `core/substitution.py`, `core/standardize.py`.
- FC: `inference/forward_chaining.py`.
- Tests: `tests/unit/test_parser.py`, `tests/unit/test_core_models.py`, `tests/unit/test_forward_chaining.py`, `tests/unit/test_parser.py and tests/unit/test_forward_chaining.py`.

Chạy demo:

```bash
python scripts/run_demo.py
python -m pytest -q
```

Trong demo, parser parse được R01; MGU minh họa `?device ↦ PC01`; FC sinh 42 fact mới và dừng ở closure 104 facts sau 4 iterations.


---

## Parser and Forward-Chaining Usage Notes

# TV2 — Parser, Unification, and Forward Chaining Handoff

## Scope

TV2 owns the mini-Horn lexer/parser and semantic validator, the shared term,
predicate and rule models, substitution and unification, and forward chaining.
The parser returns the shared core objects; inference code consumes those
objects and does not parse source strings. Rules are standardized apart with
`core/standardize.py` before inference use; `core/unification.py` supplies the
same MGU routine to FC and BC.

## Forward chaining

`run_forward_chaining(kb)` evaluates each rule body against a snapshot of known
ground facts. It carries a substitution through the body, applies it to the
head, adds only previously unseen ground facts, and repeats until a full round
adds nothing. The finite constant domain and absence of function symbols make
the closure finite for safe rules. A set prevents duplicate conclusions;
distinct rule/premise combinations are retained as `Derivation` provenance.

`ForwardResult` contains the closure in `facts`, derivations keyed by conclusion
in `provenance`, and `ForwardMetrics` for activations, attempted unifications,
new facts, and elapsed time. The current implementation computes the full
closure; it does not provide query-specific FC or a unified CLI result schema.

The TV2 checks also parse every fact, query, and test-only rule in the 12 shared
scenarios. They cover multi-variable MGU, failed unification, substitution
composition/application, reserved names during standardization, duplicate
conclusions, provenance, and a finite rule cycle.

## Reproduce the demo

From the repository root:

```bash
python scripts/run_demo.py
python evaluation/result_comparator.py
python -m unittest discover -s tests -v
```

The demo parses a rule, unifies a variable with a device constant, loads the
project Knowledge Base, and checks a ground recommendation query against the
FC closure. TV2 component checks live in `tests/unit/test_component_contracts.py`.
The comparison script evaluates all six queries in `data/queries/` against
Backward Chaining/SLD on the same KB and writes an expected/actual table to
`outputs/inference_comparison.md` plus machine-readable JSON.


---

## Unification, Substitution, and Forward-Chaining Details

# TV2 – Đợt 4: Unification, Substitution, Standardize-apart và Forward Chaining

## TV2-08 – Unification / MGU

`core/unification.py::unify(left, right)` hỗ trợ `Term` hoặc `Predicate`. Với hai predicate, tên và arity phải giống nhau; sau đó thống nhất từng cặp argument. Hàm trả `Substitution` nếu thành công và `None` nếu thất bại.

Các trường hợp được kiểm tra:

- constant–constant giống nhau: thành công; khác nhau: thất bại.
- variable–constant: biến nhận hằng.
- variable–variable: tạo liên kết biến và chuẩn hóa chuỗi thế.
- predicate khác tên hoặc khác arity: thất bại.
- `unify_all` hợp thành ràng buộc liên tiếp để tạo phép thế nhất quán.

Ngôn ngữ mini-Horn hiện không có function symbols; occurs check được giữ trong primitive thống nhất term để không chấp nhận ràng buộc tự tham chiếu.

## TV2-09 – Substitution / composition

`Substitution.apply` áp dụng lên Term, Predicate và Rule. `compose(extension)` áp dụng phép thế mới vào các giá trị đang có rồi hợp nhất phần mapping còn thiếu. Ví dụ:

```text
θ1 = {?x → ?y}
θ2 = {?y → PC01}
θ1.compose(θ2) = {?x → PC01, ?y → PC01}
```

## TV2-10 – Standardize-apart

`core/standardize.py::standardize_apart(rule, serial, reserved_names)` tạo bản sao rule với tên mới cho mọi biến trong body/head. FC và BC gọi helper này mỗi lần áp dụng rule để tránh rò/chụp biến giữa các lần suy luận.

## TV2-11 – Forward Chaining đến fixpoint

`run_forward_chaining(kb)` lặp qua rules, tìm phép hợp nhất cho từng premise với facts hiện có, nối substitutions, rồi áp dụng phép thế lên head. Chỉ head ground mới được phép sinh. Facts mới được gom trong một vòng, sau đó thêm vào closure. Dừng khi một vòng không tạo fact mới.

Không dùng phủ định/CWA: FC chỉ sinh các kết luận được chứng minh từ facts/rules dương.

## TV2-12 – Duplicate và nhiều đường suy ra

Closure lưu mỗi fact đúng một lần bằng `set`. Provenance dùng khóa theo conclusion và bộ `(rule_id, premises, substitution)`; vì vậy một fact có nhiều đường chứng minh vẫn chỉ là một fact, nhưng giữ lại tất cả derivation khác nhau.

## TV2-13 – Provenance

Mỗi derivation có:

- `rule_id`: rule đã tạo kết luận.
- `premises`: các ground facts đã thỏa mãn body.
- `substitution`: phép thế đã áp dụng cho biến của rule.

`ForwardChainingResult` trả facts, provenance và metrics (`iterations`, `rule_activations`, `attempted_unifications`, `derived_facts`). `InferenceEngine` dùng provenance để dựng proof tree cho QueryResult.

## Độ phức tạp và giới hạn

Cách triển khai hiện tại quét các facts cùng predicate cho từng premise ở mỗi vòng fixpoint; chi phí phụ thuộc số rules, số premises và số facts. Chưa tối ưu bằng semi-naive evaluation/index join. Vì mini-Horn không có function symbols và chỉ sinh ground facts từ tập constants hữu hạn, closure hữu hạn; duplicate suppression giúp chu trình kết thúc.
