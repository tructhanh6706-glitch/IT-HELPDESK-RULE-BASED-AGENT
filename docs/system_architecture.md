# System architecture

The application is organized under `src/`: core data models feed the parser and inference engines; services load the knowledge base, execute requests, and persist GUI state; explanation code serializes proof trees; the CLI and Streamlit app are user-facing adapters. JSON contracts and base fixtures remain under `schemas/` and `data/knowledge_base/`.

The Streamlit app uses `AppStateStore` backed by SQLite at `data/app_state/helpdesk.sqlite3` for durable ticket history and user-added reusable facts. Each triage run builds a fresh inference Knowledge Base from the JSON base plus those saved facts and the ticket's observations. The app database is local runtime state, separate from the version-controlled base Knowledge Base.

See the diagrams in [`diagrams/`](diagrams/).
