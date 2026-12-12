# Requirements

## Functional
- Load a vocabulary, ground facts, Horn rules, and query fixtures from JSON.
- Parse facts, queries, and rules; reject invalid syntax and unsafe rules.
- Support unification, substitution, variable standardization, forward chaining, and backward chaining.
- Return schema-valid results with answers, status, proof information, and execution metrics.
- Support CLI queries and benchmark/evaluation workflows.

## Constraints
- The implemented logic is positive definite Horn logic without function symbols or default negation.
- `UNKNOWN` means no proof was found under open-world semantics; it does not mean false.
- Search bounds are reported as resource limits rather than logical failure.

## GUI persistence supplement
- The P06 specification requires the Knowledge Base to accept new facts and refresh later inference; it does not require a database.
- The GUI stores ticket history and observations in local SQLite. Ticket observations enter the reusable working KB only after explicit review and approval; approved additions are loaded for later analyses.
- Project JSON remains the base KB. Base facts, approved additions, and current ticket observations are combined additively; conflicting observations trigger a GUI warning and proof facts are labeled by source, while neither fact is silently retracted. Sample `Ticket(...)` facts are excluded from triage to avoid collisions with generated ticket IDs. See [`streamlit_gui.md`](streamlit_gui.md) for details.
