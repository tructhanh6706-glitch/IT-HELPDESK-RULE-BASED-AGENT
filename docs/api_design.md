# API design

## Python API
- `services.knowledge_base_service.load_knowledge_base(root)` loads the JSON knowledge base.
- `services.app_state_store.AppStateStore(path)` persists GUI ticket runs and reusable ground facts in SQLite (`save_ticket_run`, `list_ticket_runs`, `get_ticket_run`, `add_fact`, and `list_facts`).
- `parser.parser.MiniHornParser` parses facts, queries, and rules.
- `services.query_service.QueryService.execute_query(query, strategy, query_id)` returns a `QueryResult` mapping.
- `inference.sld_resolution.resolve(query, knowledge_base)` runs a bounded SLD query.

## CLI
Run `python main.py --help` for query, strategy, input, and output options. JSON input and output contracts are in `schemas/`.

The Streamlit GUI stores its local application state in `data/app_state/helpdesk.sqlite3`. The JSON files in `data/knowledge_base/` remain the version-controlled base vocabulary, facts, and rules; facts added in the GUI are layered onto that base when building a GUI inference Knowledge Base.
