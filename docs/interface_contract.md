# TV1-08 — Shared Interface Contract (Đợt 3)

**Owner:** Trúc (TV1) · **Phối hợp:** Mạnh (TV2), Thư (TV3)

## 1. Package map

The repository uses top-level packages `core/`, `parser/`, `inference/`, `explanation/`, and `services/`, matching the shared architecture sheet. Phase-2 data and schemas remain under `data/` and `schemas/`.

| Module | Public contract | Owner | Phase-3 scope |
|---|---|---|---|
| `core/term.py` | `Variable(name)`, `Constant(value)`, `Term` | TV1 + TV2 | One shared term representation |
| `core/predicate.py` | `Predicate(name, args)` | TV1 + TV2 | Immutable, structural equality/hash, ordered tuple args |
| `core/rule.py` | `Rule(body, head, rule_id=None, category=None)` | TV1 + TV2 | Non-empty body; one positive head |
| `core/substitution.py` | `Substitution(mapping)`, `.apply()`, `.compose()` | TV2 | Shared mapping contract consumed by BC |
| `core/unification.py` | `unify(term_or_predicate, term_or_predicate) -> Substitution \| None` | TV2 | Common unification primitive used by FC and BC |
| `inference/forward_chaining.py` | `run_forward_chaining(kb) -> ForwardResult` | TV2 | Fixpoint closure, derivation provenance and metrics |
| `core/vocabulary.py` | `Vocabulary.from_json(path)`, `.arity_of(name)`, `.as_dict()` | TV1 | Arity lookup |
| `core/knowledge_base.py` | `KnowledgeBase(vocabulary)`, `.add_fact()`, `.add_rule()`, `.facts`, `.rules` | TV1 | Unique ground facts, rules and vocabulary |
| `parser/lexer.py` | `tokenize(text) -> list[Token]` | TV2 | Token stream and positional syntax errors |
| `parser/parser.py` | `parse_fact`, `parse_rule`, `parse_query`; `MiniHornParser` | TV2 | Mini-Horn source to shared core models |
| `inference/backward_chaining.py` | `BackwardChainingSolver(kb).solve(query, query_id)` | TV3 | SLD-style search, unique substitutions and proof tree |
| `explanation/proof_tree.py` | `ProofNode.to_dict(substitution)` | TV3 | Shared output proof-node shape |
| `services/kb_loader.py` | `load_knowledge_base(project_root)` | TV1 | Load the shared JSON KB using TV2 parser |

## 2. Invariants

- A `Variable.name` includes `?`; a `Constant.value` stores the decoded value without surrounding quotes.
- `Predicate.args` is a tuple to ensure deterministic equality/hash. Rule body is a list, as required by the architecture sheet.
- Every predicate name/arity is checked against `data/knowledge_base/predicates.json` when parsing/loading the KB.
- Facts must be ground and unique. Rules must have a non-empty positive body, one positive head, and no unsafe head variable.
- The parser never performs inference. The inference module never parses source strings.
- `unify` returns a `Substitution` on success and `None` on failure. Both FC and BC must reuse this same function.
- Output must validate against `schemas/output.schema.json`. A normal unsuccessful completed search is `UNKNOWN`; a resource-limited/incomplete search is `TIMEOUT`.

## 3. Agreed future integration signatures

These signatures complete the interface plan requested by TV1-08. The Forward Chaining core is implemented; the Phase 4 inference facade and query service remain contracts for integration.

| API | Proposed signature | Phase / owner | Contract |
|---|---|---|---|
| Parser | `parse_fact(text) -> Predicate`; `parse_rule(text) -> Rule`; `parse_query(text) -> Predicate` | Phase 3 / TV2 | Syntax and semantic validation before inference |
| Unification | `unify(left, right) -> Substitution | None` | Shared dependency / TV2 | Same implementation for FC and BC |
| Forward Chaining | `run_forward_chaining(kb) -> ForwardResult` | Implemented / TV2 | Closure, provenance and metrics; stop at fixpoint |
| Backward Chaining | `solve(query, kb) -> QueryResult` | Phase 3 / TV3 | Query answers, proof tree, used facts/rules and status |
| Inference facade | `run(query, strategy, kb) -> QueryResult` | Phase 4 / TV1 | Dispatch `forward`/`backward`, normalize the common schema |
| Query service | `execute_query(input_payload) -> dict` | Phase 4 / TV1 | Validate input, call the facade, validate output |

`QueryResult` is the exact structure described in `schemas/output.schema.json`; no separate FC/BC response format is allowed.

## 4. Public call examples

```python
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base
from inference.backward_chaining import BackwardChainingSolver

kb = load_knowledge_base(".")
parser = MiniHornParser(kb.vocabulary.as_dict())
query = parser.parse_query("Recommend(PC10, ?action)")
result = BackwardChainingSolver(kb).solve(query, query_id="Q-VAR-02")
```

## 5. Ownership and review notes

TV1 maintains a single vocabulary/KB loader and this contract. TV2 owns lexer/parser, shared model collaboration, unification/substitution, and forward chaining. TV3 owns the BC search and proof output. Both inference strategies use the shared unification and standardize-apart helpers.
