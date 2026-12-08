# System architecture

The application is organized under `src/`: core data models feed the parser and inference engines; services load the knowledge base and execute requests; explanation code serializes proof trees; the CLI is the user-facing adapter. JSON contracts and fixtures remain under `schemas/` and `data/`.

See the diagrams in [`diagrams/`](diagrams/).
