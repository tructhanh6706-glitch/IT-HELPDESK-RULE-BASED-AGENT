# TV2-16 — Đối chiếu Forward Chaining với query chuẩn

**Expected:** kết quả Backward Chaining/SLD trên cùng Knowledge Base.  
**Actual:** nghiệm lấy bằng cách hợp nhất từng query với các fact trong closure FC.

Closure: 62 facts ban đầu, 42 facts suy ra, 104 facts tổng; 134 rule activations; 1222 attempted unifications.

| Query | Expected (SLD) | Actual (FC) | Đối chiếu / giải thích |
|---|---|---|---|
| `Q-BASIC-01` `SuspectGatewayIssue(PC01)` | PROVED: `[{}]` | PROVED: `[{}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |
| `Q-BASIC-02` `Recommend(PC01, RestartRouter)` | PROVED: `[{}]` | PROVED: `[{}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |
| `Q-BASIC-03` `Flag(T1, NetworkTeam)` | PROVED: `[{}]` | PROVED: `[{}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |
| `Q-VAR-01` `SuspectGatewayIssue(?device)` | PROVED: `[{"?device": "PC01"}, {"?device": "PC07"}, {"?device": "PC08"}, {"?device": "PC09"}, {"?device": "PC10"}]` | PROVED: `[{"?device": "PC01"}, {"?device": "PC07"}, {"?device": "PC08"}, {"?device": "PC09"}, {"?device": "PC10"}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |
| `Q-VAR-02` `Recommend(PC10, ?action)` | PROVED: `[{"?action": "CheckDNSSettings"}, {"?action": "RestartRouter"}]` | PROVED: `[{"?action": "CheckDNSSettings"}, {"?action": "RestartRouter"}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |
| `Q-VAR-03` `Flag(?ticket, NetworkTeam)` | PROVED: `[{"?ticket": "T1"}, {"?ticket": "T10"}, {"?ticket": "T2"}, {"?ticket": "T5"}, {"?ticket": "T7"}, {"?ticket": "T8"}, {"?ticket": "T9"}]` | PROVED: `[{"?ticket": "T1"}, {"?ticket": "T10"}, {"?ticket": "T2"}, {"?ticket": "T5"}, {"?ticket": "T7"}, {"?ticket": "T8"}, {"?ticket": "T9"}]` | ĐẠT — Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư. |

Kết quả chung: **ĐẠT**.
