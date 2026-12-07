# FILE MAP — P06 Đợt 3 / Cả nhóm

Đường dẫn tính từ thư mục gốc `P06_Dot3_Nhom4/`.

## A. Trúc (TV1)

| File | Folder | Task | Nội dung |
|---|---|---|---|
| `docs/truc/interface_contract.md` | `docs/truc/` | TV1-08 | Contract chữ ký, kiểu dữ liệu, ownership và quy tắc tích hợp |
| `core/vocabulary.py` | `core/` | TV1-08/09 | Nạp và tra arity từ vocabulary JSON |
| `core/knowledge_base.py` | `core/` | TV1-09 | Lưu vocabulary, unique ground facts và rules; kiểm tra arity/safe rule |
| `services/kb_loader.py` | `services/` | TV1-09 | Nạp facts/rules bằng parser và model dùng chung |
| `docs/truc/core_model_review.md` | `docs/truc/` | TV1-09 | Kết quả review core model và các quyết định đã thống nhất |
| `tests/test_core_models.py` | `tests/` | TV1-09 (phối hợp) | Equality/hash, substitution composition, standardize-apart |

## B. Mạnh (TV2)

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

## C. Thư (TV3)

| File | Folder | Task | Nội dung |
|---|---|---|---|
| `inference/backward_chaining.py` | `inference/` | TV3-03 → TV3-06 | Fresh rule variables, SLD, query substitution, deduplicate answers |
| `explanation/proof_tree.py` | `explanation/` | TV3-04/05 | FACT/RULE proof nodes, serialization and used facts/rules |
| `core/substitution.py` | `core/` | TV3-05 (shared) | Apply and compose substitution |
| `core/unification.py` | `core/` | Dependency for TV3-04; TV2 shared | Unify term/predicate; returns substitution or failure |
| `docs/thu/phase3_backward_chaining_implementation.md` | `docs/thu/` | TV3-03 → TV3-06 | Thuật toán, phase boundary, command test |
| `tests/test_backward_chaining.py` | `tests/` | TV3-03 → TV3-06 | Ground/variable query, multiple answers, UNKNOWN/TIMEOUT |

## D. Shared / inherited files

| File / folder | Nội dung |
|---|---|
| `data/knowledge_base/` | Phase-2 predicates, facts, rules authored by Trúc |
| `data/scenarios/`, `data/queries/` | 12 ticket scenarios and query fixtures |
| `schemas/` | Input, output and AST JSON schemas |
| `examples/` | Phase-2 input/output and member examples |
| `outputs/phase3/` | Runtime result JSON generated during verification |
| `validation_report_phase3.json` | Test/validation summary |
| `README.md` | Install, test, demo and phase boundary |
| `pyproject.toml`, `requirements.txt` | Project/test dependencies |
| `.gitignore` | Ignore Python cache, venv and secrets |
| `MANIFEST.json` | SHA-256 manifest for packaged files |

## E. Work not claimed complete

TV2's parser, model integration, MGU/substitution, standardize-apart helper, FC closure/provenance, component tests, query comparison, module notes, and console demo are implemented. Full FC inference façade, enhanced loop detection/memoization, completed CLI, and benchmark remain later-phase integration/evaluation tasks.

## F. Chạy lại và minh chứng kiểm thử

| File | Folder | Nội dung |
|---|---|---|
| `scripts/run_phase3_examples.py` | `scripts/` | Chạy lại mọi query có `strategy=backward` và validate output schema |
| `outputs/phase3/q_basic_01.json` | `outputs/phase3/` | Query ground SuspectGatewayIssue(PC01) |
| `outputs/phase3/q_basic_02.json` | `outputs/phase3/` | Query ground Recommend(PC01, RestartRouter) |
| `outputs/phase3/q_var_01.json` | `outputs/phase3/` | Query biến trả 5 thiết bị |
| `outputs/phase3/q_var_02.json` | `outputs/phase3/` | Query biến trả 2 recommendation |
| `outputs/phase3/q_var_03.json` | `outputs/phase3/` | Query biến trả 7 ticket |
| `outputs/phase3/q_unknown_01.json` | `outputs/phase3/` | Query không chứng minh được → UNKNOWN |
| `outputs/phase3/run_summary.json` | `outputs/phase3/` | Tổng hợp số lượng đáp án và trạng thái schema |
| `validation_report_phase3.json` | Gốc | Kết quả pytest, KB load và JSON Schema validation |
