# TV2 — Parser, Unification, and Forward Chaining Handoff

## Scope

TV2 owns the mini-Horn lexer/parser and semantic validator, the shared term,
predicate and rule models, substitution and unification, and forward chaining.
The parser returns the shared core objects; inference code consumes those
objects and does not parse source strings. Rules are standardized apart with
`core/standardize.py` before inference use; `core/unification.py` supplies the
same MGU routine to FC and BC.

## Forward chaining

`run_forward_chaining(kb)` evaluates each rule body against a snapshot of known
ground facts. It carries a substitution through the body, applies it to the
head, adds only previously unseen ground facts, and repeats until a full round
adds nothing. The finite constant domain and absence of function symbols make
the closure finite for safe rules. A set prevents duplicate conclusions;
distinct rule/premise combinations are retained as `Derivation` provenance.

`ForwardResult` contains the closure in `facts`, derivations keyed by conclusion
in `provenance`, and `ForwardMetrics` for activations, attempted unifications,
new facts, and elapsed time. The current implementation computes the full
closure; it does not provide query-specific FC or a unified CLI result schema.

The TV2 checks also parse every fact, query, and test-only rule in the 12 shared
scenarios. They cover multi-variable MGU, failed unification, substitution
composition/application, reserved names during standardization, duplicate
conclusions, provenance, and a finite rule cycle.

## Reproduce the demo

From the repository root:

```bash
python scripts/run_tv2_demo.py
python scripts/compare_tv2_forward_queries.py
python -m unittest discover -s tests -v
```

The demo parses a rule, unifies a variable with a device constant, loads the
project Knowledge Base, and checks a ground recommendation query against the
FC closure. TV2 component checks live in `tests/test_tv2_components.py`.
The comparison script evaluates all six queries in `data/queries/` against
Backward Chaining/SLD on the same KB and writes an expected/actual table to
`outputs/tv2_fc_query_comparison.md` plus machine-readable JSON.
