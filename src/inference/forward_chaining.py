"""Forward Chaining for definite Horn clauses, including fixpoint and provenance."""
from __future__ import annotations
from dataclasses import dataclass, field
from itertools import count
from math import isfinite
from time import monotonic
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from inference.standardize_apart import standardize_apart
from core.substitution import Substitution
from core.term import Constant, Variable
from core.unification import unify
from explanation.proof_tree import format_predicate
from explanation.provenance import Derivation


@dataclass
class ForwardMetrics:
    iterations: int = 0
    rule_activations: int = 0
    attempted_unifications: int = 0
    derived_facts: int = 0
    steps: int = 0
    incremental: bool = False
    reused_facts: int = 0
    cache_hit: bool = False

    def to_dict(self) -> dict:
        return {
            "iterations": self.iterations,
            "rule_activations": self.rule_activations,
            "attempted_unifications": self.attempted_unifications,
            "derived_facts": self.derived_facts,
            "steps": self.steps,
            "incremental": self.incremental,
            "reused_facts": self.reused_facts,
            "cache_hit": self.cache_hit,
        }


class ForwardLimitReached(RuntimeError):
    """Raised when forward inference reaches its configured execution budget."""

    def __init__(self, message: str, code: str, metrics: ForwardMetrics):
        super().__init__(message)
        self.code = code
        self.metrics = metrics


class _ForwardBudget:
    def __init__(self, max_steps: int, max_time_ms: float, metrics: ForwardMetrics):
        if max_steps < 1 or not isfinite(max_time_ms) or max_time_ms <= 0:
            raise ValueError("max_steps and max_time_ms must be positive.")
        self.max_steps = max_steps
        self.max_time_ms = max_time_ms
        self.metrics = metrics
        self.started_at = monotonic()

    def tick(self) -> None:
        if (monotonic() - self.started_at) * 1000.0 > self.max_time_ms:
            raise ForwardLimitReached(
                f"Maximum inference time ({self.max_time_ms:g} ms) reached.",
                "TIME_LIMIT_REACHED", self.metrics,
            )
        self.metrics.steps += 1
        if self.metrics.steps > self.max_steps:
            raise ForwardLimitReached(
                f"Maximum inference steps ({self.max_steps}) reached.",
                "SEARCH_BOUND_REACHED", self.metrics,
            )


@dataclass
class ForwardChainingResult:
    facts: list[Predicate]
    base_facts: set[Predicate]
    provenance: dict[Predicate, list[dict]] = field(default_factory=dict)
    metrics: ForwardMetrics = field(default_factory=ForwardMetrics)

    def contains(self, predicate: Predicate) -> bool:
        return predicate in set(self.facts)

    def proves(self, predicate: Predicate) -> bool:
        """Return whether a ground query occurs in the closure."""
        if not predicate.is_ground:
            raise ValueError("Forward chaining expects a ground query.")
        return self.contains(predicate)

    def provenance_for(self, fact: Predicate) -> list[dict]:
        return list(self.provenance.get(fact, []))

    def to_dict(self) -> dict:
        return {
            "facts": [format_predicate(fact) for fact in self.facts],
            "provenance": {
                format_predicate(fact): list(entries)
                for fact, entries in self.provenance.items()
            },
            "metrics": self.metrics.to_dict(),
        }


def _match_body(
    body: list[Predicate],
    facts_by_name: dict[str, list[Predicate]],
    metrics: ForwardMetrics,
    index: int = 0,
    substitution: Substitution | None = None,
    used: tuple[Predicate, ...] = (),
    budget: _ForwardBudget | None = None,
    delta_index: int | None = None,
    delta_facts: set[Predicate] | None = None,
):
    """Yield each satisfying ground tuple for a rule body."""
    current = substitution or Substitution()
    if index >= len(body):
        yield current, used
        return

    atom = current.apply(body[index])
    for candidate in facts_by_name.get(atom.name, []):
        if index == delta_index and delta_facts is not None and candidate not in delta_facts:
            continue
        if budget is not None:
            budget.tick()
        metrics.attempted_unifications += 1
        theta = unify(atom, candidate)
        if theta is None:
            continue
        composed = current.compose(theta)
        yield from _match_body(body, facts_by_name, metrics, index + 1, composed,
                               (*used, candidate), budget, delta_index, delta_facts)


def run_forward_chaining(knowledge_base: KnowledgeBase, max_steps: int = 20000,
                         max_time_ms: float = 5000) -> ForwardChainingResult:
    """Compute the least fixed point of a positive definite Horn KB.

    Only new ground facts are appended. Each distinct derivation is retained in
    provenance even when its conclusion was already present via another path.
    The absence of function symbols and the finite constant set make the ground
    closure finite; duplicate suppression ensures cycle termination.
    """
    return _materialize(knowledge_base, max_steps, max_time_ms)


def extend_forward_chaining(knowledge_base: KnowledgeBase,
                            previous: ForwardChainingResult,
                            new_facts: list[Predicate], max_steps: int = 20000,
                            max_time_ms: float = 5000) -> ForwardChainingResult:
    """Extend a materialized closure using semi-naive evaluation of new facts."""
    return _materialize(knowledge_base, max_steps, max_time_ms,
                        previous=previous, delta=set(new_facts))


def _materialize(knowledge_base: KnowledgeBase, max_steps: int, max_time_ms: float,
                 previous: ForwardChainingResult | None = None,
                 delta: set[Predicate] | None = None) -> ForwardChainingResult:
    if previous is None:
        facts = list(knowledge_base.facts)
        base_facts = set(facts)
        provenance: dict[Predicate, list[dict]] = {}
        derivation_keys: dict[Predicate, set[tuple]] = {}
    else:
        facts = list(previous.facts)
        base_facts = set(previous.base_facts) | set(knowledge_base.facts)
        provenance = {
            fact: [Derivation(row["rule_id"], row["premises"], row["substitution"],
                              getattr(row, "rule_index", None)) for row in rows]
            for fact, rows in previous.provenance.items()
        }
        derivation_keys = {
            fact: {(row["rule_id"], tuple(row["premises"]),
                    tuple(sorted(row["substitution"].items()))) for row in rows}
            for fact, rows in provenance.items()
        }
        delta = set(delta or ())
    fact_set = set(facts)
    if previous is not None:
        # Delta facts must participate in joins alongside the retained closure.
        # Keep already-derived facts in place, but promote them to base facts above.
        for fact in delta:
            if fact not in fact_set:
                facts.append(fact)
                fact_set.add(fact)
    metrics = ForwardMetrics(incremental=previous is not None,
                             reused_facts=len(previous.facts) if previous is not None else 0,
                             cache_hit=previous is not None and not delta)
    budget = _ForwardBudget(max_steps, max_time_ms, metrics)
    serial_counter = count(1)

    frontier = delta
    while previous is None or frontier:
        metrics.iterations += 1
        facts_by_name: dict[str, list[Predicate]] = {}
        for fact in facts:
            facts_by_name.setdefault(fact.name, []).append(fact)

        pending: list[Predicate] = []
        pending_set: set[Predicate] = set()

        for rule_index, rule in enumerate(knowledge_base.rules, start=1):
            positions = (None,) if previous is None else range(len(rule.body))
            if not rule.body and previous is not None:
                continue
            seen_activations: set[tuple] = set()
            for delta_index in positions:
                if previous is not None and not any(
                    fact.name == rule.body[delta_index].name for fact in frontier
                ):
                    continue
                budget.tick()
                serial = next(serial_counter)
                reserved = {
                    arg.name for atom in [*rule.body, rule.head] for arg in atom.args
                    if isinstance(arg, Variable)
                }
                fresh_rule, renamed = standardize_apart(rule, serial, reserved)
                matches = _match_body(
                    fresh_rule.body, facts_by_name, metrics, budget=budget,
                    delta_index=delta_index,
                    delta_facts=frontier if previous is not None else None,
                )
                for substitution, premises in matches:
                    conclusion = substitution.apply(fresh_rule.head)
                    if not isinstance(conclusion, Predicate) or not conclusion.is_ground:
                        # Safe rules plus ground premises should guarantee ground heads.
                        continue

                    premise_texts = [format_predicate(item) for item in premises]
                    rule_id = rule.rule_id or f"RULE-{rule_index:03d}"
                    binding = {}
                    for old_name, fresh_var in renamed.items():
                        resolved = substitution.apply(fresh_var)
                        if isinstance(resolved, Constant):
                            binding[old_name] = resolved.value
                    key = (rule_id, tuple(premise_texts), tuple(sorted(binding.items())))
                    if key not in seen_activations:
                        metrics.rule_activations += 1
                        seen_activations.add(key)
                    seen = derivation_keys.setdefault(conclusion, set())
                    if key not in seen:
                        seen.add(key)
                        provenance.setdefault(conclusion, []).append(
                            Derivation(rule_id, premise_texts, binding, rule_index)
                        )

                    if conclusion not in fact_set and conclusion not in pending_set:
                        pending.append(conclusion)
                        pending_set.add(conclusion)

        if not pending:
            break
        for fact in pending:
            fact_set.add(fact)
            facts.append(fact)
        metrics.derived_facts += len(pending)
        if previous is not None:
            frontier = set(pending)

    # The metric counts unique newly materialized facts; elapsed time is measured
    # by the facade so the result remains reusable by benchmarks.
    return ForwardChainingResult(facts=facts, base_facts=base_facts,
                                 provenance=provenance, metrics=metrics)


# Compatibility alias used by the FC/BC comparison tools.
ForwardResult = ForwardChainingResult
