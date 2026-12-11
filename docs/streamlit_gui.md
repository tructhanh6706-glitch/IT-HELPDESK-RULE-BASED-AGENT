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

1. Enter a ticket ID and device ID, select Forward or Backward Chaining, and provide observations.
2. Submit the form to run the selected strategy against a fresh in-memory copy of the project Knowledge Base.
4. Review team assignments, diagnostic hypotheses, and suggested actions. Expand each result to inspect its proof tree, supporting facts, and rule IDs.
5. Download the structured triage result as JSON when needed.

The interface only offers predicates categorized as `Observation` in `data/knowledge_base/predicates.json`. It does not infer false observations from unchecked boxes. `Suspect...` results remain hypotheses. Priority scoring is not shown because the current Knowledge Base has no priority predicates or rules.

## Work areas

- **Dashboard** shows predicate, fact, and rule counts; processed tickets in this browser session; Knowledge Base readiness; and a short explanation of FC and BC.
- **Smart Ticket Triage** accepts ticket/device IDs and observations, lets the user select FC or BC, and displays diagnoses, team assignments, recommendations, proof trees, facts, rules, and query metrics.
- **Inference Playground** runs a Horn query such as `Recommend(PC10, ?action)` with either inference strategy and displays PROVED/UNKNOWN/TIMEOUT, substitutions, evidence, proof trees, and inference time.
- **Inference Replay & Explanation** replays events returned in `result["trace"]`. Previous, Next, Play, Pause, and Restart operate on the selected real query result. The event, supporting evidence, substitutions, and available proof tree are shown together. No illustrative events are generated.

The existing CLI remains available through `python main.py`.
