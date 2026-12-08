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
