# Logic design

The knowledge base uses positive definite Horn rules. Variables are standardized apart before each rule application. Unification returns a most-general substitution; forward chaining repeats rule matching to a fixpoint, while backward chaining applies depth-first SLD resolution with loop and resource-bound controls. Proof nodes preserve matched facts, applied rules, and substitutions.

`InferenceEngine` retains the FC closure and its provenance for its lifetime. On a fact update, semi-naive evaluation indexes the new delta together with the retained closure, joins rules at each matching delta premise, and propagates newly derived facts as the next frontier until reaching a fixpoint. A rule change or fact removal invalidates the cache and triggers full materialization. FC metrics indicate whether a result was incremental, reused prior facts, or used an unchanged-cache hit.

The implementation lives in `src/core/`, `src/parser/`, `src/inference/`, and `src/explanation/`.
