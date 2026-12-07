# P06 – Predicate Dictionary

## 1. Mục đích

Tài liệu này là từ điển Predicate thống nhất cho Facts, Rules và Queries của IT Helpdesk Rule-Based Agent. Vocabulary được thiết kế theo các nhóm sự cố trong kế hoạch: DNS, Gateway, Wi-Fi, Network Timeout, quan sát xung đột và thiếu thông tin.

## 2. Quy ước

- Tên Predicate dùng PascalCase.
- Variable bắt đầu bằng `?`, ví dụ `?d`, `?t`, `?h`.
- Constant bắt đầu bằng chữ hoa hoặc đặt trong dấu nháy.
- `arity` bằng đúng số lượng đối số.
- Facts là ground atoms, không chứa variable.
- Core engine chỉ dùng positive predicates; không dùng `not`, phủ định mặc định hoặc function symbols.
- Các kết luận chẩn đoán dùng tiền tố `Suspect` để thể hiện giả thuyết, không khẳng định nguyên nhân thực tế.

## 3. Predicate Vocabulary

Từ điển đề xuất có **24 Predicate**, vượt ngưỡng tối thiểu 10 Predicate.

| Predicate | Arity | Kiểu đối số theo thứ tự | Nhóm | Ý nghĩa | Ví dụ |
|---|---:|---|---|---|---|
| `NoInternet` | 1 | DeviceID | Observation | Thiết bị không truy cập được Internet | `NoInternet(PC01)` |
| `WifiAssociated` | 1 | DeviceID | Observation | Thiết bị đã liên kết với mạng Wi-Fi | `WifiAssociated(PC01)` |
| `WifiDisconnected` | 1 | DeviceID | Observation | Thiết bị đang mất kết nối Wi-Fi | `WifiDisconnected(PC03)` |
| `GatewayUnreachable` | 1 | DeviceID | Observation | Không thể truy cập Gateway của thiết bị | `GatewayUnreachable(PC01)` |
| `GatewayReachable` | 1 | DeviceID | Observation | Có thể truy cập Gateway của thiết bị | `GatewayReachable(PC05)` |
| `DNSLookupFailed` | 1 | DeviceID | Observation | Truy vấn/phân giải DNS thất bại trên thiết bị | `DNSLookupFailed(PC02)` |
| `NetworkTimeout` | 2 | DeviceID, HostID | Observation | Kết nối từ thiết bị tới host bị timeout | `NetworkTimeout(PC04, Server01)` |
| `HasValidIP` | 1 | DeviceID | Observation | Thiết bị được ghi nhận có địa chỉ IP hợp lệ | `HasValidIP(PC01)` |
| `IPAssigned` | 2 | DeviceID, IPAddressID | Observation | Địa chỉ IP được gán cho thiết bị | `IPAssigned(PC01, IP01)` |
| `UsesDNS` | 2 | DeviceID, DNSServerID | Observation | Thiết bị sử dụng DNS server được chỉ định | `UsesDNS(PC01, DNS01)` |
| `MissingGatewayData` | 1 | DeviceID | Observation | Thông tin Gateway của thiết bị đang thiếu trong ticket | `MissingGatewayData(PC06)` |
| `Ticket` | 2 | TicketID, DeviceID | Context | Ticket liên quan đến một thiết bị | `Ticket(T1, PC01)` |
| `SuspectGatewayIssue` | 1 | DeviceID | Derived | Giả thuyết nghi ngờ sự cố Gateway | `SuspectGatewayIssue(PC01)` |
| `RequireGatewayInspection` | 1 | DeviceID | Derived | Cần kiểm tra Gateway | `RequireGatewayInspection(PC01)` |
| `SuspectDNSIssue` | 1 | DeviceID | Derived | Giả thuyết nghi ngờ sự cố DNS | `SuspectDNSIssue(PC02)` |
| `RequireDNSCheck` | 1 | DeviceID | Derived | Cần kiểm tra cấu hình DNS | `RequireDNSCheck(PC02)` |
| `SuspectWiFiIssue` | 1 | DeviceID | Derived | Giả thuyết nghi ngờ sự cố Wi-Fi | `SuspectWiFiIssue(PC03)` |
| `RequireWiFiReconnect` | 1 | DeviceID | Derived | Cần kết nối lại Wi-Fi | `RequireWiFiReconnect(PC03)` |
| `SuspectNetworkTimeoutIssue` | 1 | DeviceID | Derived | Giả thuyết nghi ngờ vấn đề timeout mạng | `SuspectNetworkTimeoutIssue(PC04)` |
| `RequireNetworkStabilityCheck` | 1 | DeviceID | Derived | Cần kiểm tra độ ổn định mạng | `RequireNetworkStabilityCheck(PC04)` |
| `SuspectNetworkConfigurationIssue` | 1 | DeviceID | Derived | Giả thuyết nghi ngờ lỗi cấu hình mạng do quan sát xung đột | `SuspectNetworkConfigurationIssue(PC05)` |
| `NeedMoreGatewayData` | 1 | DeviceID | Derived | Cần thu thập thêm dữ liệu Gateway | `NeedMoreGatewayData(PC06)` |
| `Recommend` | 2 | DeviceID, Action | Output | Đề xuất hành động xử lý cho thiết bị | `Recommend(PC01, RestartRouter)` |
| `Flag` | 2 | TicketID, Team | Output | Phân loại/chuyển ticket cho nhóm xử lý | `Flag(T1, NetworkTeam)` |

## 4. Kiểu đối số

| Kiểu | Ý nghĩa | Ví dụ |
|---|---|---|
| DeviceID | Mã thiết bị | `PC01` |
| TicketID | Mã ticket | `T1` |
| HostID | Máy chủ/đích mạng | `Server01` |
| IPAddressID | Định danh địa chỉ IP trong bộ dữ liệu | `IP01` |
| DNSServerID | Định danh DNS server | `DNS01` |
| Action | Hành động được đề xuất | `RestartRouter` |
| Team | Nhóm tiếp nhận ticket | `NetworkTeam` |

## 5. Nguyên tắc tương thích

1. Parser phải kiểm tra tên Predicate và arity theo dictionary này.
2. Facts, Rules và Queries phải dùng đúng cách viết tên và số lượng đối số.
3. TV2 sử dụng cùng định nghĩa Predicate trong `core/predicate.py`.
4. TV3 dùng cùng vocabulary khi tạo goal, proof tree và kết quả truy vấn.
5. Nếu cần đổi tên hoặc arity, phải cập nhật dictionary, JSON data, schema và các module liên quan trong cùng một quyết định nhóm.
