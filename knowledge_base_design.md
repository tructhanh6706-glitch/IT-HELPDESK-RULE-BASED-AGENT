# P06 – Knowledge Base Horn Design

## 1. Mục đích và phạm vi

Knowledge Base dùng để lưu các observation Facts và definite Horn Rules phục vụ suy luận chẩn đoán IT. Các nhóm tình huống gồm DNS, Gateway, Wi-Fi, timeout mạng, quan sát mâu thuẫn và thiếu thông tin.

## 2. Mô hình

`KB = Facts + Rules + Predicate Vocabulary`

- Fact: ground predicate đã được cung cấp/ghi nhận.
- Rule: `Rule(body, head)`, body là danh sách premise kết hợp AND, head là đúng một positive predicate.
- Query: predicate mà người dùng muốn chứng minh.

Dạng Horn:

```text
P1(?x) & P2(?x) & ... & Pn(?x) => Q(?x)
```

## 3. Quy tắc an toàn

- Chỉ definite Horn clauses với predicate dương.
- Mỗi rule có một head; body có một hoặc nhiều premise.
- Mọi variable xuất hiện ở head phải xuất hiện ở body (range-restricted/safe head variable).
- Không hỗ trợ function symbols trong phiên bản bắt buộc.
- Không dùng negation-as-failure hoặc Closed World Assumption.
- Thiếu Fact không đồng nghĩa Fact sai; không chứng minh được Query thì `UNKNOWN`.
- Observation đối nghịch được biểu diễn bằng các predicate dương riêng, ví dụ `GatewayReachable(d)` và `GatewayUnreachable(d)`.
- Kết luận chẩn đoán là giả thuyết `Suspect...`.
- Duplicate ground facts không được thêm lại; có thể lưu nhiều provenance/đường chứng minh.

## 4. Danh sách 20 Rules

| ID | Nhóm | Body | Head |
|---|---|---|---|
| R01 | gateway | `NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)` | `SuspectGatewayIssue(?d)` |
| R02 | gateway | `SuspectGatewayIssue(?d)` | `RequireGatewayInspection(?d)` |
| R03 | gateway | `RequireGatewayInspection(?d)` | `Recommend(?d, RestartRouter)` |
| R04 | gateway | `SuspectGatewayIssue(?d) & Ticket(?t, ?d)` | `Flag(?t, NetworkTeam)` |
| R05 | dns | `NoInternet(?d) & DNSLookupFailed(?d)` | `SuspectDNSIssue(?d)` |
| R06 | dns | `SuspectDNSIssue(?d)` | `RequireDNSCheck(?d)` |
| R07 | dns | `RequireDNSCheck(?d)` | `Recommend(?d, CheckDNSSettings)` |
| R08 | dns | `SuspectDNSIssue(?d) & Ticket(?t, ?d)` | `Flag(?t, NetworkTeam)` |
| R09 | wifi | `NoInternet(?d) & WifiDisconnected(?d)` | `SuspectWiFiIssue(?d)` |
| R10 | wifi | `SuspectWiFiIssue(?d)` | `RequireWiFiReconnect(?d)` |
| R11 | wifi | `RequireWiFiReconnect(?d)` | `Recommend(?d, ReconnectWiFi)` |
| R12 | wifi | `SuspectWiFiIssue(?d) & Ticket(?t, ?d)` | `Flag(?t, WirelessTeam)` |
| R13 | timeout | `NetworkTimeout(?d, ?h) & GatewayUnreachable(?d)` | `SuspectNetworkTimeoutIssue(?d)` |
| R14 | timeout | `SuspectNetworkTimeoutIssue(?d)` | `RequireNetworkStabilityCheck(?d)` |
| R15 | timeout | `RequireNetworkStabilityCheck(?d)` | `Recommend(?d, CheckNetworkStability)` |
| R16 | conflict | `GatewayReachable(?d) & GatewayUnreachable(?d)` | `SuspectNetworkConfigurationIssue(?d)` |
| R17 | conflict | `SuspectNetworkConfigurationIssue(?d)` | `Recommend(?d, CollectGatewayDiagnostics)` |
| R18 | missing | `MissingGatewayData(?d) & NoInternet(?d)` | `NeedMoreGatewayData(?d)` |
| R19 | missing | `NeedMoreGatewayData(?d)` | `Recommend(?d, CollectGatewayData)` |
| R20 | conflict | `SuspectNetworkConfigurationIssue(?d) & Ticket(?t, ?d)` | `Flag(?t, NetworkTeam)` |

## 5. Các tầng suy luận

### Chuỗi Gateway – ba tầng suy luận

```text
Facts:
  NoInternet(PC01)
  WifiAssociated(PC01)
  GatewayUnreachable(PC01)

R01 -> SuspectGatewayIssue(PC01)          [tầng suy luận 1]
R02 -> RequireGatewayInspection(PC01)     [tầng suy luận 2]
R03 -> Recommend(PC01, RestartRouter)     [tầng suy luận 3]
```

Tương tự, DNS dùng R05→R06→R07; Wi-Fi dùng R09→R10→R11; timeout dùng R13→R14→R15.


## 6. Quy tắc và hành động đầu ra

- Gateway: `RestartRouter`.
- DNS: `CheckDNSSettings`.
- Wi-Fi: `ReconnectWiFi`.
- Timeout: `CheckNetworkStability`.
- Conflict: `CollectGatewayDiagnostics`.
- Missing information: `CollectGatewayData`.
- Ticket gateway/DNS/configuration: `NetworkTeam`.
- Ticket Wi-Fi: `WirelessTeam`.

Các action/team là constants dùng trong output predicates `Recommend(device, action)` và `Flag(ticket, team)`.

## 7. Kiểm tra an toàn biến

Tất cả 20 Rules trong `data/knowledge_base/rules.json` đã được rà soát theo điều kiện: biến ở head phải có mặt ở body. Ví dụ rule sai `NoInternet(?d) => Recommend(?d, ?action)` bị từ chối vì `?action` không xuất hiện trong body.

## 8. Giới hạn và giả định

- Các Rules là heuristic tri thức IT phục vụ demo học thuật, không phải quy trình khắc phục đã được kiểm định cho mọi môi trường thực tế.
- Kết luận `Suspect...` và `Recommend...` chỉ là giả thuyết/khuyến nghị theo dữ liệu đầu vào.
- Rule R16 chỉ ghi nhận hai observation Gateway mâu thuẫn và đề xuất thu thập chẩn đoán; không suy ra chắc chắn thiết bị hỏng.
