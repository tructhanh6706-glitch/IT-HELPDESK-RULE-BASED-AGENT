# Logic design

The knowledge base uses positive definite Horn rules. Variables are standardized apart before each rule application. Unification returns a most-general substitution; forward chaining repeats rule matching to a fixpoint, while backward chaining applies depth-first SLD resolution with loop and resource-bound controls. Proof nodes preserve matched facts, applied rules, and substitutions.

The implementation lives in `src/core/`, `src/parser/`, `src/inference/`, and `src/explanation/`.
