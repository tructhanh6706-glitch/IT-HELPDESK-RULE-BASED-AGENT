"""Forward Chaining for definite Horn clauses, including fixpoint and provenance."""
from __future__ import annotations
from dataclasses import dataclass, field
from itertools import count
from time import perf_counter
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.standardize import standardize_apart
from core.substitution import Substitution
from core.term import Constant, Variable
from core.unification import unify
from explanation.proof_tree import format_predicate


@dataclass(frozen=True)
class Derivation:
    """One proof path for a derived fact."""

    rule_id: str | None
    rule_index: int
    premises: tuple[Predicate, ...]


@dataclass
class ForwardMetrics:
    iterations: int = 0
    rule_activations: int = 0
    attempted_unifications: int = 0
    derived_facts: int = 0
    elapsed_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "iterations": self.iterations,
            "rule_activations": self.rule_activations,
            "attempted_unifications": self.attempted_unifications,
            "derived_facts": self.derived_facts,
            "elapsed_seconds": self.elapsed_seconds,
        }


@dataclass
class ForwardChainingResult:
    facts: list[Predicate]
    base_facts: set[Predicate]
    provenance: dict[Predicate, list[dict]] = field(default_factory=dict)
    metrics: ForwardMetrics = field(default_factory=ForwardMetrics)

    def contains(self, predicate: Predicate) -> bool:
        return predicate in set(self.facts)

    def proves(self, predicate: Predicate) -> bool:
        """Return whether a ground query belongs to the computed closure."""
        if not predicate.is_ground:
            raise ValueError("Forward chaining proves expects a ground query.")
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
):
    """Yield each satisfying ground tuple for a rule body."""
    current = substitution or Substitution()
    if index >= len(body):
        yield current, used
        return

    atom = current.apply(body[index])
    for candidate in facts_by_name.get(atom.name, []):
        metrics.attempted_unifications += 1
        theta = unify(atom, candidate)
        if theta is None:
            continue
        composed = current.compose(theta)
        yield from _match_body(body, facts_by_name, metrics, index + 1, composed, (*used, candidate))


def run_forward_chaining(knowledge_base: KnowledgeBase) -> ForwardChainingResult:
    """Compute the least fixed point of a positive definite Horn KB.

    Only new ground facts are appended. Each distinct derivation is retained in
    provenance even when its conclusion was already present via another path.
    The absence of function symbols and the finite constant set make the ground
    closure finite; duplicate suppression ensures cycle termination.
    """
    started = perf_counter()
    facts = list(knowledge_base.facts)
    fact_set = set(facts)
    base_facts = set(facts)
    provenance: dict[Predicate, list[dict]] = {}
    derivation_keys: dict[Predicate, set[tuple]] = {}
    metrics = ForwardMetrics()
    serial_counter = count(1)

    while True:
        metrics.iterations += 1
        facts_by_name: dict[str, list[Predicate]] = {}
        for fact in facts:
            facts_by_name.setdefault(fact.name, []).append(fact)

        pending: list[Predicate] = []
        pending_set: set[Predicate] = set()

        for rule_index, rule in enumerate(knowledge_base.rules, start=1):
            serial = next(serial_counter)
            reserved = {
                arg.name for atom in [*rule.body, rule.head] for arg in atom.args
                if isinstance(arg, Variable)
            }
            fresh_rule, renamed = standardize_apart(rule, serial, reserved)
            for substitution, premises in _match_body(fresh_rule.body, facts_by_name, metrics):
                metrics.rule_activations += 1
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
                entry = {
                    "rule_id": rule_id,
                    "premises": premise_texts,
                    "substitution": binding,
                }
                key = (rule_id, tuple(premise_texts), tuple(sorted(binding.items())))
                seen = derivation_keys.setdefault(conclusion, set())
                if key not in seen:
                    seen.add(key)
                    provenance.setdefault(conclusion, []).append(entry)

                if conclusion not in fact_set and conclusion not in pending_set:
                    pending.append(conclusion)
                    pending_set.add(conclusion)

        if not pending:
            break
        for fact in pending:
            fact_set.add(fact)
            facts.append(fact)
        metrics.derived_facts += len(pending)

    # The metric counts unique newly materialized facts; elapsed time is measured
    # by the facade so the result remains reusable by benchmarks.
    metrics.elapsed_seconds = perf_counter() - started
    return ForwardChainingResult(
        facts=facts,
        base_facts=base_facts,
        provenance=provenance,
        metrics=metrics,
    )


# Backwards-compatible name used by the benchmark scripts.
ForwardResult = ForwardChainingResult
