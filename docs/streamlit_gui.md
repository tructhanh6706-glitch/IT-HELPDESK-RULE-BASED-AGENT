# Streamlit GUI

The GUI has four work areas: Dashboard, Smart Ticket Triage, Inference Playground,
and Inference Replay & Explanation.

## Run locally

From the project root, install the project dependencies and start Streamlit:

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints the local URL in the terminal and opens the application in a browser.

## Triage workflow

1. The app previews the next ticket ID; enter the device ID, select Forward or Backward Chaining, and provide observations.
2. Submit the form to run the selected strategy against the project Knowledge Base plus saved shared facts.
3. Review team assignments, diagnostic hypotheses, and suggested actions. Expand each result to inspect its proof tree, supporting facts, and rule IDs.
4. The complete result, strategy, observations, and ticket/device identifiers are saved automatically as a ticket-specific history record. Ticket observations do not become shared Knowledge Base facts.
5. Download the structured triage result as JSON, or select a saved run to view it or run it again.

## Persistent facts and history

- **Lịch sử** lists saved triage runs across app restarts. Selecting a run restores the saved result and makes it available to Inference Replay. **Chạy lại ticket này** runs the saved observations against the current project KB and reusable facts, then creates a new history entry.
- **Quản trị KB** has separate **KB người dùng** and **KB Admin** views. The user view keeps the fact submission form, status counts, and the full submitted-fact table. New manual submissions and observations from completed tickets enter **Chờ duyệt** and are excluded from inference. The admin view provides approve, reject-with-required-reason, and approved-fact removal actions.
- The fact summary shows total submissions, approved, pending, and rejected counts. Approved facts are the only submitted facts included in inference; pending and rejected submissions remain excluded.
- Reviewers can approve or reject pending facts, and remove approved facts from the shared set. Approved shared facts are loaded into each new ticket KB and into the Playground's session KB. Ticket observations remain scoped to ticket history unless approved.
- Ticket IDs are reserved atomically at submission. Each history record stores processing status; failures remain visible in history. The review panel is not protected by authentication or role-based access control yet.
- Runtime state is stored in `data/app_state/helpdesk.sqlite3` using Python's built-in SQLite support. The file is local and ignored by Git; copy it separately when backing up history and fact submissions.
- The Dashboard's processed-ticket and fact counts include persistent records/facts.

The interface only offers predicates categorized as `Observation` in `data/knowledge_base/predicates.json`. It does not infer false observations from unchecked boxes. `Suspect...` results remain hypotheses. Priority scoring is not shown because the current Knowledge Base has no priority predicates or rules.

## Work areas

- **Dashboard** shows predicate, fact, and rule counts; total saved ticket runs; Knowledge Base readiness; and a short explanation of FC and BC.
- **Smart Ticket Triage** accepts ticket/device IDs and observations, lets the user select FC or BC, displays diagnoses, team assignments, recommendations, proof trees, facts, rules, and query metrics, saves each ticket and its observations automatically, and provides ticket history and shared-fact management.
- **Inference Playground** runs a Horn query such as `Recommend(PC10, ?action)` with either inference strategy and displays PROVED/UNKNOWN/TIMEOUT, substitutions, evidence, proof trees, and inference time.
- **Inference Replay & Explanation** replays events returned in `result["trace"]`. Previous, Next, Play, Pause, and Restart operate on the selected real query result. The event, supporting evidence, substitutions, and available proof tree are shown together. No illustrative events are generated.

The existing CLI remains available through `python main.py`.
