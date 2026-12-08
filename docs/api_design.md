# API design

## Python API
- `services.knowledge_base_service.load_knowledge_base(root)` loads the JSON knowledge base.
- `parser.parser.MiniHornParser` parses facts, queries, and rules.
- `services.query_service.QueryService.execute_query(query, strategy, query_id)` returns a `QueryResult` mapping.
- `inference.sld_resolution.resolve(query, knowledge_base)` runs a bounded SLD query.

## CLI
Run `python main.py --help` for query, strategy, input, and output options. JSON input and output contracts are in `schemas/`.
