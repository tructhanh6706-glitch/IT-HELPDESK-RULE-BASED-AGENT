# P06 – File Map bàn giao Đợt 4

## Thư mục gốc

| File | Vị trí | Mục đích |
|---|---|---|
| `README.md` | Gốc | Hướng dẫn cài đặt, test, CLI và giới hạn |
| `main.py` | Gốc | CLI entry point (TV1-12) |
| `requirements.txt` | Gốc | Thư viện pytest/jsonschema |
| `pyproject.toml` | Gốc | Cấu hình project và pytest |
| `MANIFEST.json` | Gốc | SHA-256, kích thước và đường dẫn file trong ZIP |
| `validation_report_phase4.json` | Gốc | Kết quả kiểm tra bàn giao Đợt 4 |

## Source dùng chung

| File | Folder | Task |
|---|---|---|
| `term.py`, `predicate.py`, `rule.py`, `vocabulary.py` | `core/` | Core model nền |
| `knowledge_base.py` | `core/` | TV1-11: duplicate guard, KB revision |
| `substitution.py` | `core/` | TV2-09: apply/compose/restrict |
| `unification.py` | `core/` | TV2-08: MGU và unify_all |
| `standardize.py` | `core/` | TV2-10: đổi tên biến rule fresh |
| `lexer.py`, `parser.py`, `validator.py` | `parser/` | Parser mini-Horn Đợt 3 (kế thừa) |
| `proof_tree.py` | `explanation/` | TV3-09: ProofNode/ProofTree |
| `kb_loader.py` | `services/` | Nạp vocabulary/facts/rules/input JSON |
| `query_service.py` | `services/` | TV1-11: cập nhật KB và execute query |

## Theo thành viên
| File | Folder | Task | Nội dung |
|---|---|---|---|
| `parser/lexer.py` | `parser/` | TV2-04 | Tokenizer có position và lỗi từ vựng |
| `parser/parser.py` | `parser/` | TV2-05/06 | Recursive-descent parse fact, query, multi-premise rule |
| `parser/validator.py` | `parser/` | TV2-05/07 | Kiểm tra tên predicate, arity, fact ground và unsafe rule |
| `docs/tv2_syntax_algorithm_notes.md` | `docs/` | TV2-01 | Ghi chú model, cú pháp, MGU/substitution, standardize-apart và FC |
| `core/term.py` | `core/` | TV2-03 reuse | Variable/Constant model |
| `core/predicate.py` | `core/` | TV1-09/TV2-03 reuse | Predicate structural equality/hash |
| `core/rule.py` | `core/` | TV1-09/TV2-03 reuse | Definite Horn Rule model |
| `core/substitution.py` | `core/` | TV2-09 | Apply and compose variable substitutions |
| `core/unification.py` | `core/` | TV2-08 | Shared first-order term/predicate unification |
| `inference/forward_chaining.py` | `inference/` | TV2-11/12/13 | Fixpoint closure, duplicate elimination, derivation provenance and metrics |
| `docs/mini_horn_grammar.md` | `docs/` | TV2-02 | EBNF, quy ước, ví dụ hợp lệ/không hợp lệ |
| `docs/term_predicate_rule_design.md` | `docs/` | TV2-03 | Shared model specification |
| `docs/tv2_module_handoff.md` | `docs/` | TV2-17/18 | TV2 module notes and reproducible demo instructions |
| `core/standardize.py` | `core/` | TV2-10 (shared) | Standardize rule variables apart |
| `tests/test_tv2_components.py` | `tests/` | TV2-04 → TV2-16 | Parser, MGU/substitution and FC unit/integration checks |
| `scripts/run_tv2_demo.py` | `scripts/` | TV2-18 | Reproducible parser, unify and FC console demo |
| `scripts/compare_tv2_forward_queries.py` | `scripts/` | TV2-16 | Compare FC closure with standard-query SLD answers |
| `outputs/tv2_fc_query_comparison.md`, `outputs/tv2_fc_query_comparison.json` | `outputs/` | TV2-16 | Expected/actual table and reproducible comparison data |
| `docs/TV2-16_Doi_chieu_FC_voi_query_chuan.docx` | `docs/` | TV2-16 | Word report with method, metrics, six query comparisons and acceptance result |

### Trúc – TV1

| File | Folder | Task |
|---|---|---|
| `inference_engine.py` | `inference/` | TV1-10: facade FC/BC, output chuẩn hóa |
| `query_service.py` | `services/` | TV1-11: KB update và query service |
| `knowledge_base.py` | `core/` | TV1-11: add_fact, duplicate và revision |
| `main.py` | Gốc | TV1-12: CLI |
| `phase4_inference_facade_cli.md` | `docs/truc/` | Tài liệu contract, KB update và CLI |

### Mạnh – TV2

| File | Folder | Task |
|---|---|---|
| `unification.py` | `core/` | TV2-08: MGU |
| `substitution.py` | `core/` | TV2-09: apply/compose |
| `standardize.py` | `core/` | TV2-10: standardize-apart |
| `forward_chaining.py` | `inference/` | TV2-11/12/13: fixpoint, duplicate và provenance |
| `phase4_unification_forward_chaining.md` | `docs/manh/` | Pseudocode, contract, giới hạn và metrics |

### Thư – TV3

| File | Folder | Task |
|---|---|---|
| `backward_chaining.py` | `inference/` | TV3-07/08/10: loop, bound, trace SLD |
| `proof_tree.py` | `explanation/` | TV3-09: serialize proof tree |
| `output.schema.json` | `schemas/` | Contract QueryResult, metrics và trace tùy chọn |
| `phase4_loop_detection_trace.md` | `docs/thu/` | Loop key, bound, proof tree, trace event |
TV2's parser, model integration, MGU/substitution, standardize-apart helper, FC closure/provenance, component tests, query comparison, module notes, and console demo are implemented. Full FC inference façade, enhanced loop detection/memoization, completed CLI, and benchmark remain later-phase integration/evaluation tasks.

## Kiểm thử và outputs

| File/folder | Vị trí | Nội dung |
|---|---|---|
| `test_forward_chaining.py` | `tests/` | Fixpoint, ground facts, duplicate, multi-provenance, cycle, FC/BC parity |
| `test_integration_phase4.py` | `tests/` | Standardize-apart, loop, bound, KB update, output schema |
| `test_unification_phase4.py` | `tests/` | MGU, mismatches, composition, unify_all |
| `run_phase4_examples.py` | `scripts/` | Tạo lại demo outputs và validate schema |
| `cli_default_results.json` | `outputs/phase4/` | Chạy CLI mặc định trên basic_queries.json (3 QueryResult) |
| `cli_custom_input_result.json` | `outputs/phase4/` | Chạy CLI bằng input JSON ghép theo input schema |
| `outputs/phase4/*.json` | `outputs/phase4/` | Kết quả CLI, FC/BC, KB update, cycle, bound, closure/provenance |
| `input.schema.json` | `schemas/` | Input JSON contract |
| `horn_ast.schema.json` | `schemas/` | AST contract Đợt 2 |
| `predicates.json`, `facts.json`, `rules.json` | `data/knowledge_base/` | Dữ liệu tri thức chung |
| `basic_queries.json`, `variable_queries.json` | `data/queries/` | Query mẫu |
