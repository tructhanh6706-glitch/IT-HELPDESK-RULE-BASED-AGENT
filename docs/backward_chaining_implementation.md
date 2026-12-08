# Thư (TV3) — Đợt 3: Backward Chaining / SLD

## Files owned

- `inference/backward_chaining.py`: standardize-apart từng lần thử rule; prove goal bằng facts trước, sau đó rules có cùng predicate head; giải tuần tự các subgoals; nối substitution; loại nghiệm trùng theo substitution của query.
- `explanation/proof_tree.py`: biểu diễn FACT/RULE node, serialize proof tree và thu thập used facts/rules.
- `tests/unit/test_backward_chaining.py` và `tests/unit/test_core_models.py`: ground query, variable query, multiple answers, UNKNOWN, TIMEOUT, fresh variables và substitution composition.

## Search flow

1. Apply accumulated substitution to current goal.
2. Try matching ground facts; each success produces a FACT leaf.
3. Standardize each candidate rule apart, unify goal with the fresh rule head.
4. Prove body premises in their declared order, carrying the composed substitution.
5. Create a RULE node containing original `rule_id`, rule-variable bindings and child proofs.
6. Project only original query variables into the answer; discard duplicate substitutions.

## Output contract

Every result uses `strategy="backward"` and conforms to `schemas/output.schema.json`. `PROVED` contains one or more unique answers; a completed unsuccessful search returns `UNKNOWN`; exceeding the configured depth/step bound returns `TIMEOUT` with `error` and no partial answers.

## Phase boundary

The current solver uses a configurable depth/step safety bound to avoid an unbounded call stack. Full visited/memo/loop detection and dedicated bound analysis belong to TV3 Phase-4 tasks TV3-07/08 and are not claimed complete here.

## Test command

```bash
python -m pytest tests/unit/test_backward_chaining.py tests/unit/test_core_models.py -q
```
