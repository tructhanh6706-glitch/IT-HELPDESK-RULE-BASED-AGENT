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
