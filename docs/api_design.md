# API design

## Python API
- `services.knowledge_base_service.load_knowledge_base(root)` loads the JSON knowledge base.
- `services.app_state_store.AppStateStore(path)` persists GUI ticket runs and ground-fact submissions in SQLite, including ticket ID reservation/status and fact review (`next_ticket_id`, `reserve_ticket_id`, `complete_ticket`, `fail_ticket`, `submit_fact`, `list_submitted_facts`, `list_pending_facts`, `approve_fact`, `reject_fact(expression, reason)`, `list_managed_facts`, `remove_managed_fact`, `list_rejected_facts`, `fact_status_counts`, `list_ticket_runs`, and `get_ticket_run`). Only approved facts are returned to inference; rejection reasons are retained for review.
- `parser.parser.MiniHornParser` parses facts, queries, and rules.
- `services.query_service.QueryService.execute_query(query, strategy, query_id)` returns a `QueryResult` mapping.
- `inference.sld_resolution.resolve(query, knowledge_base)` runs a bounded SLD query.

## CLI
Run `python main.py --help` for query, strategy, input, and output options. JSON input and output contracts are in `schemas/`.

The Streamlit GUI stores its local application state in `data/app_state/helpdesk.sqlite3`. The JSON files in `data/knowledge_base/` remain the version-controlled base vocabulary, facts, and rules. Only approved facts are layered onto the base when building a GUI inference Knowledge Base; ticket observations and manual submissions enter the local review queue first.
