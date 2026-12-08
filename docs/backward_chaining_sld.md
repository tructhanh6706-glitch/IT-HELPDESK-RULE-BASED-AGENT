# TV3-01 — Nghiên cứu Backward Chaining và SLD Resolution

Người phụ trách: Thư (TV3). Ngày soạn: 05/12/2026.

Trạng thái: Bản nháp để review. Chưa đánh dấu hoàn thành: tiêu chí nghiệm thu yêu cầu sơ đồ luồng BC/SLD được nhóm thống nhất. Đây là thiết kế và ví dụ chạy tay, chưa phải thuật toán đã cài đặt hoặc kết quả kiểm thử thực tế.

## 1. Mục tiêu và phạm vi

Giải thích cách chứng minh query bằng facts và definite Horn rules; cách hợp nhất, nối phép thế, trả nhiều đáp án và tạo cây chứng minh. Tài liệu này làm đầu vào cho TV3-02 (schema kết quả) và TV3-03–10 (hiện thực BC, kiểm soát thực thi và explanation).

Core chỉ nhận predicate dương, rule có một head và body gồm các predicate hội. Không dùng phủ định mặc định, function symbols hoặc solver đóng gói. Biến bắt đầu bằng `?`; hằng viết hoa hoặc nằm trong dấu nháy. Ví dụ dưới dùng `&` và `=>` theo bảng phân công; grammar cuối cùng phải được nhóm xác nhận.

Thiếu fact không có nghĩa fact sai. `Suspect...` biểu diễn giả thuyết có căn cứ, không khẳng định nguyên nhân thực tế.

## 2. Khái niệm

| Khái niệm | Ý nghĩa |
| --- | --- |
| Fact | Predicate ground, không có biến, ví dụ `NoInternet(PC01)` |
| Rule | `Body1 & ... & BodyN => Head` |
| Query/goal | Predicate cần chứng minh, có thể chứa biến |
| Subgoal | Điều kiện trong body cần chứng minh để suy ra head |
| MGU, θ | Phép thế tổng quát nhất hợp nhất hai biểu thức, nếu tồn tại |
| Resolvent | Danh sách goal mới sau một bước resolution |
| Backtracking | Quay lại thử lựa chọn fact/rule khác để tìm lời giải |
| Standardize-apart | Đổi tên biến rule thành tên mới trước mỗi lần thử rule |

Backward Chaining bắt đầu từ query, tìm fact khớp trực tiếp hoặc rule có head hợp nhất được với goal. Với rule, tiếp tục chứng minh toàn bộ body. SLD Resolution là cơ chế thực hiện việc này trên definite clauses: chọn một goal, hợp nhất với head của một clause, rồi thay goal bằng body và áp dụng MGU lên toàn bộ resolvent.

Facts có thể xem là clause có body rỗng. Đạt danh sách goal rỗng nghĩa là một nhánh chứng minh thành công. Chỉ việc một premise thành công chưa đủ chứng minh cả rule.

## 3. Một bước SLD và hợp thành phép thế

Với danh sách goal `[G | Rest]`, chọn clause đã đổi tên biến `H :- Body`. Nếu `μ = unify(G, H)` thành công:

```text
GoalsNext = apply(μ, Body + Rest)
θNext = compose(μ, θ)
```

Quy ước trong tài liệu: `compose(μ, θ)` thỏa `apply(compose(μ, θ), t) = apply(μ, apply(θ, t))`. Nhóm cần thống nhất quy ước này với API của Mạnh; không suy đoán thứ tự từ tên hàm.

Ví dụ: `θ = {?x → ?y}`, `μ = {?y → PC01}` thì phép thế tổng hợp phải khiến cả `?x` và `?y` trở thành `PC01`. Khi trả kết quả, chỉ giữ biến của query gốc và chuẩn hóa chuỗi ánh xạ; không lộ biến nội bộ.

`unify` cần phân biệt thành công với phép thế rỗng `{}` và thất bại, chẳng hạn `None`. Không dùng `if not substitution` để kiểm tra thất bại.

Standardize-apart phải đổi nhất quán mọi lần xuất hiện của cùng biến trong cả head và body. Mỗi lần áp dụng lại cùng rule dùng bộ tên mới; helper dùng chung với Mạnh.

## 4. Pseudocode BC/SLD cơ bản

Pseudocode dưới mô tả tìm kiếm và nối phép thế. Cơ chế kết thúc với đệ quy được thảo luận riêng ở mục 6; đây chưa phải thuật toán hoàn chỉnh bảo đảm kết thúc.

```text
SOLVE(query, kb, limits):
    queryVars = variables(query)
    answers = map từ đáp án chuẩn hóa đến các chứng minh
    for (θ, proof) in SEARCH([query], {}, kb, limits):
        answer = normalize(project(θ, queryVars))
        answers[answer].add(proof)
    return answers và trạng thái hoàn tất/giới hạn thực thi

SEARCH(goals, θ, kb, limits):
    CHECK_LIMITS(limits)             # phát tín hiệu riêng nếu bị dừng
    if goals rỗng:
        yield (θ, chứng minh của nhánh hiện tại)
        return

    G = goal đầu tiên của goals
    Rest = phần còn lại
    for clause in candidate facts và rules cùng tên/arity với G:
        CHECK_LIMITS(limits)
        C = fresh_copy(clause)       # fact ground không cần đổi biến
        μ = unify(G, C.head)         # gọi implementation dùng chung
        if μ là FAILURE:
            ghi sự kiện unification thất bại nếu bật trace
            continue
        nextGoals = apply(μ, C.body + Rest)
        nextθ = compose(μ, θ)
        ghi bước resolution: G, clause ID, μ, nextGoals
        for result in SEARCH(nextGoals, nextθ, kb, limits):
            yield result kèm bước chứng minh tương ứng
```

Thiết kế ban đầu đề xuất chọn goal trái nhất và thử fact trước rule, theo thứ tự ổn định. Không dừng sau fact/lời giải đầu tiên: phải thử các lựa chọn còn lại để trả nhiều nghiệm. Mỗi nhánh có substitution và trạng thái chứng minh riêng; backtracking không được làm thay đổi dữ liệu nhánh khác.

## 5. Sơ đồ luồng

```mermaid
flowchart TD
    A[Nhận query đã parse và KB hợp lệ] --> B[Khởi tạo goal và phép thế rỗng]
    B --> C{Vượt giới hạn?}
    C -->|Có| L[Ghi lý do dừng và đáp án từng phần nếu có]
    C -->|Không| D{Danh sách goal rỗng?}
    D -->|Có| E[Lưu đáp án duy nhất và chứng minh]
    E --> K{Còn lựa chọn để thử?}
    D -->|Không| F[Chọn goal và clause ứng viên]
    F --> G{Có clause chưa thử?}
    G -->|Không| K
    G -->|Có| H[Đổi tên biến và unify goal với head]
    H --> I{Unify thành công?}
    I -->|Không| F
    I -->|Có| J[Thay goal bằng body, áp dụng và nối phép thế]
    J --> C
    K -->|Có| M[Backtrack, khôi phục trạng thái nhánh]
    M --> F
    K -->|Không| N[Tổng hợp kết quả khi tìm kiếm hoàn tất]
```

Sơ đồ thể hiện tìm kiếm cơ bản. Khi hiện thực, bước chọn/mở rộng goal phải tích hợp cơ chế xử lý chu trình đã thống nhất ở mục 6.

## 6. Chu trình, tính đầy đủ và trạng thái thực thi

Depth-first search đơn thuần có thể lặp vô hạn dù tồn tại nhánh chứng minh khác. Không dùng một tập `visited` toàn cục để bỏ mọi goal từng gặp: goal đó có thể cần xét lại với binding hoặc nhánh khác.

Ví dụ cần kiểm tra khi thiết kế loop detection:

```text
Edge(A, B).
Edge(B, C).
Edge(?x, ?y) => Reach(?x, ?y).
Reach(?x, ?z) & Edge(?z, ?y) => Reach(?x, ?y).
Query: Reach(A, ?dest)
Expected answers: ?dest = B và ?dest = C
```

Cắt đệ quy chỉ vì gặp lại dạng goal tương đương có thể làm mất đáp án `C`. So sánh vòng lặp cũng cần chuẩn hóa biến vì standardize-apart liên tục tạo tên mới.

Đề xuất để nhóm review: dùng tabling theo goal tương đương modulo đổi tên biến; lưu các đáp án đã biết, theo dõi phụ thuộc và tiếp tục các goal chờ khi có đáp án mới đến fixpoint. Với chương trình function-free, facts ground và rule an toàn trên miền hằng hữu hạn, cách này có cơ sở để kết thúc; vẫn cần giới hạn thời gian/bộ nhớ. Nếu chọn DFS có bound cho phiên bản đầu, phải công bố giới hạn đầy đủ của lời giải và không gọi tìm kiếm bị cắt là đã tìm hết.

| Tình huống | Ý nghĩa kết quả |
| --- | --- |
| Tìm kiếm hoàn tất, có đáp án | `PROVED`, tập đáp án đã tìm đầy đủ trong phạm vi hỗ trợ |
| Tìm kiếm hoàn tất, không có đáp án | `UNKNOWN`, không suy ra FALSE hoặc UNSAT |
| Chạm giới hạn thời gian | `TIMEOUT`; kết quả có thể chưa đầy đủ |
| Chạm giới hạn bộ nhớ | `OUT_OF_MEMORY`; kết quả có thể chưa đầy đủ |
| Chạm depth/step bound | Ghi lý do dừng riêng; nhóm cần chốt cách ánh xạ vào schema |

Không gọi depth bound là hết thời gian hoặc hết bộ nhớ nếu các giới hạn đó chưa bị vượt. Workbook yêu cầu trạng thái giới hạn riêng với UNKNOWN nhưng chưa quy định rõ tên cho depth/step bound. TV3-02 cần giải quyết điểm này. Trường hợp có đáp án trước khi bị dừng cũng cần lưu rõ đáp án từng phần và mức độ hoàn tất; chưa chốt tên field trong TV3-01.

## 7. Ví dụ chạy tay: gateway

```text
F1: NoInternet(PC01)
F2: WifiAssociated(PC01)
F3: GatewayUnreachable(PC01)
F4: Ticket(T1, PC01)

R1: NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)
    => SuspectGatewayIssue(?d)
R2: SuspectGatewayIssue(?d) => Recommend(?d, RestartRouter)
R3: Ticket(?t, ?d) & SuspectGatewayIssue(?d) => Flag(?t, NetworkTeam)
```

Query: `Recommend(PC01, ?action)`.

1. Đổi biến R2 thành `?d_r2_1`. Hợp nhất head với query được `?d_r2_1 → PC01`, `?action → RestartRouter`.
2. Goal còn lại: `SuspectGatewayIssue(PC01)`.
3. Đổi biến R1 thành `?d_r1_1`. Hợp nhất head được `?d_r1_1 → PC01`.
4. Giải lần lượt `NoInternet(PC01)`, `WifiAssociated(PC01)`, `GatewayUnreachable(PC01)` bằng F1, F2, F3. Phép thế ở các bước khớp ground có thể rỗng và vẫn thành công.
5. Hết subgoal: trả `?action = RestartRouter`, trạng thái `PROVED` nếu quá trình tìm kiếm hoàn tất.

```text
Recommend(PC01, RestartRouter) [R2]
└── SuspectGatewayIssue(PC01) [R1]
    ├── NoInternet(PC01) [F1]
    ├── WifiAssociated(PC01) [F2]
    └── GatewayUnreachable(PC01) [F3]
```

F4 và R3 không cần cho query này. Query `Flag(T1, NetworkTeam)` cần F4, R3 và chứng minh SuspectGatewayIssue.

Lưu ý: chuỗi chẩn đoán → khuyến nghị trong ví dụ chỉ có hai lần áp dụng rule trên một đường chứng minh; việc liệt kê ba kết quả không tự chứng minh đã đạt yêu cầu ba tầng. Có thể bổ sung fixture riêng `Recommend(?d, RestartRouter) => NeedsRouterRestart(?d)` rồi query `NeedsRouterRestart(PC01)` để tạo ba lần áp dụng rule R1 → R2 → rule bổ sung. Rule này chỉ là ví dụ nghiên cứu, cần Trúc review trước khi đưa vào KB chính thức.

## 8. Ví dụ biên và tiêu chí kiểm tra dự kiến

Các kết quả dưới là expected từ phân tích bằng tay, chưa được chạy bằng code.

| Trường hợp | Dữ liệu/query | Expected |
| --- | --- | --- |
| Fact trực tiếp | Query `NoInternet(PC01)` với F1 | Thành công dù MGU rỗng |
| Query có biến | `Recommend(PC01, ?action)` | `RestartRouter`, không lộ biến nội bộ |
| Nhiều đáp án | Thêm `SuspectGatewayIssue(?d) => Recommend(?d, CheckGateway)` | Hai action duy nhất |
| Thiếu dữ liệu | Bỏ F3 khỏi KB, hỏi `SuspectGatewayIssue(PC01)` | UNKNOWN nếu tìm kiếm hoàn tất |
| Xung đột hằng | Fact `NoInternet(PC01)`, query `NoInternet(PC02)` | Không hợp nhất, UNKNOWN khi hết lựa chọn |
| Hội nhất quán | `Link(A,B)`, `Link(C,D)`, rule `Link(?x,?y) & Link(?y,?z) => Path2(?x,?z)` | Không chứng minh Path2 từ hai fact này |
| Hai chứng minh | Hai rule suy cùng một đáp án | Một đáp án; có thể giữ nhiều đường chứng minh |
| Chu trình không seed | `A(?x) => B(?x)` và `B(?x) => A(?x)` | Kết thúc bằng loop handling đầy đủ, hoặc trạng thái giới hạn nếu bị cắt |
| Chu trình có seed | Thêm `A(PC01)`, hỏi `B(PC01)` | PROVED; không để nhánh lặp che mất lời giải |
| Đệ quy có nhiều nghiệm | Ví dụ Reach ở mục 6 | Đủ B và C; không cắt mất nghiệm |
| Rule áp dụng nhiều lần | Cùng rule ở nhiều nhánh | Biến mới độc lập, không rò phép thế |
| Vượt tài nguyên | Ngưỡng thời gian/bộ nhớ được cấu hình | Trạng thái đúng nguyên nhân; không giả UNKNOWN |

## 9. Proof tree và trace

Proof tree ghi một chứng minh thành công: goal đã áp dụng phép thế, fact hoặc rule ID, các premise con và phép thế liên quan. Trace ghi quá trình tìm kiếm: lựa chọn đã thử, unify thành công/thất bại, backtrack, loop handling và lý do dừng. Nhánh thất bại trong trace không được hiển thị như bằng chứng của kết luận thành công.

Không cần liệt kê vô hạn các chứng minh khi KB có chu trình. Nhóm cần chốt cách giữ chứng minh hữu hạn hoặc biểu diễn tham chiếu DAG; loại trùng đáp án không đồng nghĩa xóa mọi đường chứng minh khác.

Đối với FC, Mạnh cung cấp provenance (rule và premises tạo fact); Thư phối hợp chuẩn hóa cách dựng explanation cho cả hai chiến lược. Thiết kế field JSON cụ thể thuộc TV3-02 và schema chung của Trúc.

## 10. Phụ thuộc và điểm cần nhóm xác nhận

| Nội dung cần chốt | Phối hợp |
| --- | --- |
| Model biến/hằng, equality/hash; KB chỉ chứa ground facts hợp lệ | Trúc + Mạnh + Thư |
| Grammar chính thức, dấu kết thúc fact, `&`/`=>` | Mạnh + Trúc |
| `unify` trả failure thế nào; hướng compose; apply có sửa tại chỗ không | Mạnh + Thư |
| Một helper standardize-apart dùng chung | Mạnh + Thư |
| Tabling hay DFS có bound; mức độ đầy đủ của nhiều nghiệm | Cả nhóm |
| Status khi chạm depth/step bound; đáp án từng phần | Cả nhóm, chốt ở TV3-02 |
| Proof tree/trace chung, giới hạn số chứng minh | Mạnh + Thư + Trúc |
| Định nghĩa metrics và benchmark cùng KB/query/cấu hình | Thư + Mạnh |

## 11. Checklist bàn giao TV3-01

- [x] Mô tả chứng minh từ facts/rules bằng BC/SLD.
- [x] Giải thích MGU, apply, composition và standardize-apart.
- [x] Có pseudocode cơ bản và sơ đồ luồng để review.
- [x] Có query biến, nhiều đáp án, proof tree và ví dụ chạy tay.
- [x] Nêu giới hạn chu trình, tính đầy đủ và trạng thái tài nguyên.
- [x] Liệt kê phụ thuộc và câu hỏi cần thống nhất.
- [ ] Nhóm review và xác nhận sơ đồ BC/SLD.
- [ ] Lưu minh chứng review rồi cập nhật TV3-01 trong workbook.

## 12. Nguồn và ghi nhận

- `Phancongchitiet_congviec_AI_N4.xlsx` do người dùng cung cấp: sheet THƯ (TV3-01), Nguyên tắc kỹ thuật, Kiến trúc Interface, Test Cases, Tích hợp, Quyết định rủi ro.
- `final_report.docx` do người dùng cung cấp: Master Project Plan, mục II, Phase 2/4/5/6, phân công Member 3 và mô tả inference/explanation/evaluation.
- README của repository tại thời điểm soạn: đặc tả dự kiến; chưa có mã nguồn engine để kiểm chứng.
- Tài liệu được Codex hỗ trợ soạn và đối chiếu với nguồn của nhóm. Thư cần tự chạy tay các ví dụ, giải thích pseudocode và ghi nhận điều chỉnh sau review. Các ví dụ/đề xuất bổ sung trong tài liệu chưa phải quyết định đã được nhóm thông qua.
