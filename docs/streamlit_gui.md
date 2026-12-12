# Streamlit GUI

The app uses a sidebar for Dashboard, Smart Ticket Triage, Inference Playground, and
Inference Replay. Smart Ticket Triage contains three sections: ticket analysis, history,
and review of reusable facts. The layout uses flat blue, white, and gray surfaces.

## Run locally

From the project root:

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually `http://localhost:8501`).

## Ticket workflow

1. Open **Phân tích ticket**. The next ticket ID is shown read-only (`T1`, `T2`, …); it is allocated when the form is submitted.
2. Enter a device ID, choose Forward or Backward Chaining, then select only confirmed observations. Fill every parameter for a multi-argument observation.
3. Submit the ticket. The app loads base JSON facts plus only previously reviewed and approved reusable facts. The current ticket's observations are saved to its history record.
4. Review team assignments, diagnostic hypotheses, recommendations, proof trees, supporting facts, rules, and query metrics. A `Suspect...` result is a hypothesis, not a confirmed cause.
5. Open **Lịch sử** to inspect saved analyses or download their JSON. Open **Facts dùng lại** to review ticket observations; approve a fact only if it should be reused in later inference. Open **Replay** to replay trace events from current or saved ticket queries.

Unchecked observations mean unknown; the app does not infer their negation. The current vocabulary has no priority predicates/rules, so the UI does not rank ticket severity.

Each analysis combines the project's base JSON facts, explicitly approved reusable facts, and the current ticket observations. If an observation contradicts a base or approved fact for the same device, the GUI shows a conflict warning and labels each proof fact by source (base KB, approved reusable fact, or current ticket). Both facts remain available to the rules; the app does not automatically decide which one is correct. Ticket-ID facts from the sample KB are excluded from ticket triage so sample ticket IDs cannot collide with generated IDs; they remain available in the inference playground.

## Work areas

- **Tổng quan** shows vocabulary, fact, rule, and saved-ticket counts; KB readiness; and the roles of FC and BC.
- **Phân tích ticket**, **Truy vấn**, and **Lịch sử** explain observations, hypotheses, team routing, and recommendations in Vietnamese. Each result describes which rule conditions led to it and marks diagnoses as hypotheses. Rule IDs, predicate expressions, substitutions, facts, proof trees, and raw JSON remain available in collapsible technical-detail sections.
- **Truy vấn** runs Horn queries such as `Recommend(PC10, ?action)` using either strategy, explains the question and answers in Vietnamese, and distinguishes “not proved” from “false”. Metrics include descriptions of steps, rule activations, unifications, derived facts, and measured memory.
- **Replay** explains the current step in plain language, supports stepping through the real trace, and keeps the full human-readable trace and technical JSON collapsed until requested. It does not fabricate events.
- **Lịch sử** lists persisted ticket records with readable observations and lets the user inspect the explanation or download the complete result JSON.
- **Facts dùng lại** separates observations awaiting review from approved reusable facts. Approved facts show their source and can be removed without deleting ticket history. A technical entry form is available for managers who need to add a verified observation directly.

## Local persistence and base knowledge

`data/ticket_history.sqlite3` stores ticket records, results, observations, and the user's explicitly approved reusable facts. Ticket observations are never loaded into later inference until reviewed and approved. The base files `data/knowledge_base/predicates.json`, `facts.json`, and `rules.json` are not modified. The SQLite file is ignored by Git and remains on this machine after Streamlit stops. Back it up to keep local history; removing it clears local history and approved add-on facts.

The existing CLI remains available through `python main.py`.
