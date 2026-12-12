# API design

## Python API
- `services.knowledge_base_service.load_knowledge_base(root)` loads the JSON knowledge base.
- `services.app_state_store.AppStateStore(path)` persists GUI ticket runs and ground-fact submissions in SQLite (`save_ticket_run`, `list_ticket_runs`, `get_ticket_run`, `submit_fact`, `list_pending_facts`, `fact_status_counts`, `add_fact`, and `list_facts`). GUI submissions remain pending and are excluded from inference; `add_fact` is reserved for trusted already-approved setup.
- `parser.parser.MiniHornParser` parses facts, queries, and rules.
- `services.query_service.QueryService.execute_query(query, strategy, query_id)` returns a `QueryResult` mapping.
- `inference.sld_resolution.resolve(query, knowledge_base)` runs a bounded SLD query.

## CLI
Run `python main.py --help` for query, strategy, input, and output options. JSON input and output contracts are in `schemas/`.

The Streamlit GUI stores its local application state in `data/app_state/helpdesk.sqlite3`. The JSON files in `data/knowledge_base/` remain the version-controlled base vocabulary, facts, and rules. Only approved facts are layered onto the base when building a GUI inference Knowledge Base; GUI submissions wait for a future admin approval flow.
