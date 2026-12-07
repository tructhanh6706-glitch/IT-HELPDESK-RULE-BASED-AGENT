"""Semi-naive-style fixpoint evaluation for positive definite Horn rules."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import count
from time import perf_counter

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.substitution import Substitution
from core.standardize import standardize_apart
from core.unification import unify


@dataclass(frozen=True, slots=True)
class Derivation:
    """One proof path for a derived fact."""

    rule_id: str | None
    rule_index: int
    premises: tuple[Predicate, ...]


@dataclass(frozen=True, slots=True)
class ForwardMetrics:
    rule_activations: int
    attempted_unifications: int
    derived_facts: int
    elapsed_seconds: float


@dataclass
class ForwardResult:
    """The least fixpoint and every distinct discovered proof path."""

    facts: list[Predicate]
    provenance: dict[Predicate, list[Derivation]]
    metrics: ForwardMetrics

    def proves(self, query: Predicate) -> bool:
        """Return whether a ground query belongs to the computed closure."""
        if not query.is_ground:
            raise ValueError("ForwardResult.proves expects a ground query.")
        return query in set(self.facts)


def _body_matches(
    rule: Rule,
    facts: list[Predicate],
    attempted: list[int],
) -> list[tuple[Substitution, tuple[Predicate, ...]]]:
    matches: list[tuple[Substitution, tuple[Predicate, ...]]] = [(Substitution(), ())]
    for premise in rule.body:
        next_matches: list[tuple[Substitution, tuple[Predicate, ...]]] = []
        candidates = [fact for fact in facts if fact.name == premise.name]
        for substitution, chosen in matches:
            instantiated = substitution.apply(premise)
            for fact in candidates:
                attempted[0] += 1
                extension = unify(instantiated, fact)
                if extension is not None:
                    next_matches.append((substitution.compose(extension), chosen + (fact,)))
        matches = next_matches
        if not matches:
            break
    return matches


def run_forward_chaining(kb: KnowledgeBase) -> ForwardResult:
    """Compute the KB closure, deduplicating facts and retaining proof paths.

    Rules are evaluated in rounds against a stable snapshot. The loop terminates
    at the least fixpoint because safe rules without function symbols can only
    produce constants already present in the finite KB.
    """
    started = perf_counter()
    facts = kb.facts
    known = set(facts)
    provenance: dict[Predicate, list[Derivation]] = {}
    proof_keys: dict[Predicate, set[tuple[int, tuple[Predicate, ...]]]] = {}
    rule_activations = 0
    attempted_unifications = [0]
    derived_facts = 0
    rule_serial = count(1)

    while True:
        snapshot = list(facts)
        additions: list[Predicate] = []
        for rule_index, original_rule in enumerate(kb.rules):
            # Every round evaluates each rule in a fresh variable scope; each
            # candidate binding then gets its own independent substitution.
            rule, _ = standardize_apart(original_rule, next(rule_serial))
            matches = _body_matches(rule, snapshot, attempted_unifications)
            for substitution, premises in matches:
                head = substitution.apply(rule.head)
                if not isinstance(head, Predicate) or not head.is_ground:
                    # Safety validation should make this unreachable; keep the
                    # inference boundary defensive if a Rule was mutated later.
                    continue
                rule_activations += 1
                key = (rule_index, premises)
                seen_for_head = proof_keys.setdefault(head, set())
                if key not in seen_for_head:
                    seen_for_head.add(key)
                    provenance.setdefault(head, []).append(
                        Derivation(rule.rule_id, rule_index, premises)
                    )
                if head not in known:
                    known.add(head)
                    additions.append(head)
        if not additions:
            break
        facts.extend(additions)
        derived_facts += len(additions)

    metrics = ForwardMetrics(
        rule_activations=rule_activations,
        attempted_unifications=attempted_unifications[0],
        derived_facts=derived_facts,
        elapsed_seconds=perf_counter() - started,
    )
    return ForwardResult(facts, provenance, metrics)
