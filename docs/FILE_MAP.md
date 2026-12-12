# Project File Map

| Path | Responsibility |
|---|---|
| `src/core/` | Shared Term, Predicate, Rule, Vocabulary, KnowledgeBase, substitution, and unification. |
| `src/parser/` | Mini-Horn lexer, parser, syntax errors, and semantic validation. |
| `src/inference/` | Forward closure, SLD proof search, variable standardization, and loop controls. |
| `src/explanation/` | Proof nodes, proof-tree serialization, provenance, and trace formatting. |
| `src/services/` | Knowledge-base loading, query execution, schema validation, and benchmark setup. |
| `src/services/app_state_store.py` | Local SQLite persistence for ticket history and reusable ground facts. |
| `src/evaluation/` | Result parity and performance metrics. |
| `src/interface/` | CLI and display adapters. |
| `src/utils/` | JSON, configuration, logging, and timing helpers. |
| `benchmarks/run_benchmark.py` | Scenario outcomes and FC/BC parity/performance data. |
| `benchmarks/benchmark_config.json` | Benchmark repetition count and query fixture path. |
| `data/knowledge_base/` | Predicate vocabulary, ground facts, and Horn rules. |
| `data/queries/` | Default, variable, and benchmark query fixtures. |
| `data/scenarios/` | Ticket scenarios and expected results. |
| `schemas/` | JSON contracts for input, output, and parsed logic. |
| `tests/unit/` | Core model, parser, and inference behavior. |
| `tests/integration/` | CLI, service, schema, and cross-module behavior. |
| `tests/integration/test_incremental_forward_chaining.py` | Incremental FC delta joins, closure parity, provenance, and cache reuse regression. |
| `tests/integration/test_app_state_persistence.py` | Durable storage and retrieval tests for ticket results and reusable facts. |
| `data/app_state/helpdesk.sqlite3` | Runtime SQLite database created by the GUI; excluded from version control. |
| `tests/scenarios/` | Scenario-based semantic coverage. |
| `scripts/run_demo.py` | End-to-end demonstration of parsing, unification, FC, and BC. |
| `scripts/run_validation.py` | Compile, test, schema, demo, and CLI validation. |
| `scripts/run_scenario_validation.py` | Scenario, semantic, and inference-parity checks used by the main validation runner. |
| `scripts/build_project_documents.py` | Generate editable report and presentation sources plus PDF deliverables. |
| `tests/conftest.py` | Shared test fixtures. |
| `outputs/inference/` | Reproducible user-facing query results. |
| `outputs/explanations/` | Proof trees, provenance, and trace evidence. |
| `outputs/test_results/` | Validation logs, reports, and scenario evidence. |
| `outputs/benchmarks/` | Inference performance and comparison results. |
| `reports/` | Generated reports, figures, and tables. |
| `presentation/` | Generated slides and presentation assets. |
| `README.md` | Setup, architecture, usage, and implemented repository structure. |

## Common commands

```bash
pip install -r requirements.txt
python -m pytest -q
python -m compileall -q src benchmarks tests scripts main.py
python scripts/run_demo.py
python scripts/run_validation.py
python benchmarks/run_benchmark.py
python scripts/build_project_documents.py
```
