# TV1-09 — Core Model Review (Đợt 3)

**Owner:** Trúc (TV1) · **Peer:** Mạnh (TV2)

## Review checklist

| Item | Decision / implementation | Review result |
|---|---|---|
| Term | `Variable` and `Constant` are frozen dataclasses; `Term` is their union | Pass |
| Variable naming | Variable name retains leading `?` | Pass |
| Predicate | `Predicate(name, args)`; args normalized to tuple | Pass |
| Equality/hash | Frozen structural equality/hash over name and ordered args | Pass |
| Rule | `Rule(body: list[Predicate], head: Predicate, rule_id, category)` | Pass |
| Horn shape | Non-empty positive body and exactly one positive head | Pass |
| Safe variables | Every head variable must occur in body; enforced in parser and KB | Pass |
| Vocabulary | One vocabulary map loaded from Phase-2 predicates JSON | Pass |
| Facts | Only ground facts; duplicates are ignored by KB | Pass |
| Parser/model boundary | Parser creates model; KB validates model; inference receives models only | Pass |

## Resolved interface points

1. Use a tuple for `Predicate.args`; a list is converted at construction. This makes the model hashable and suitable for fact deduplication.
2. Keep `Rule.body` as a list to match the workbook architecture contract. `Rule` itself is not used as a set/dictionary key.
3. Keep `rule_id` and `category` as metadata; they do not participate in logical matching.
4. Use `Variable.name` including `?` everywhere, including substitution keys and output answer names.
5. Use the exact vocabulary arity. There is no zero-argument predicate in the agreed mini-Horn grammar.
6. Keep one parser/validator implementation and one `KnowledgeBase` model for all members.

## Evidence

- `tests/unit/test_core_models.py`
- `tests/unit/test_parser.py`
- `tests/unit/test_backward_chaining.py`
- `outputs/test_results/backward_chaining_validation.json`

This is a technical review artifact produced with the Phase-3 code. Peer review by TV2 is still pending before the workbook status is changed from `Chờ review` to `Hoàn thành`.
