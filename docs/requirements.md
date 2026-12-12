# Requirements

## Functional
- Load a vocabulary, ground facts, Horn rules, and query fixtures from JSON.
- Parse facts, queries, and rules; reject invalid syntax and unsafe rules.
- Support unification, substitution, variable standardization, forward chaining, and backward chaining.
- Return schema-valid results with answers, status, proof information, and execution metrics.
- Support CLI queries and benchmark/evaluation workflows.
- Persist GUI ticket results and history across restarts; store validated GUI ground-fact submissions as pending and use them in inference only after approval.

## Constraints
- The implemented logic is positive definite Horn logic without function symbols or default negation.
- `UNKNOWN` means no proof was found under open-world semantics; it does not mean false.
- Search bounds are reported as resource limits rather than logical failure.
