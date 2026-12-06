"""Depth-first SLD-style Backward Chaining for positive definite Horn clauses."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from itertools import count
from typing import Iterator

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Variable, Constant, Term
from core.substitution import Substitution
from core.unification import unify
from explanation.proof_tree import ProofNode, format_predicate


class SearchLimitReached(RuntimeError):
    pass


@dataclass
class SearchBudget:
    max_depth: int
    max_steps: int
    steps: int = 0

    def tick(self, depth: int) -> None:
        if depth > self.max_depth:
            raise SearchLimitReached(f"Maximum proof depth ({self.max_depth}) reached.")
        self.steps += 1
        if self.steps > self.max_steps:
            raise SearchLimitReached(f"Maximum inference steps ({self.max_steps}) reached.")


def _variables(predicate: Predicate) -> set[str]:
    return {arg.name for arg in predicate.args if isinstance(arg, Variable)}


def standardize_apart(rule: Rule, serial: int, reserved_names: set[str] | None = None) -> tuple[Rule, dict[str, Variable]]:
    """Return a fresh-variable copy of a rule for one application.

    `reserved_names` prevents generated names from capturing a query/KB variable.
    """
    names = sorted({term.name for atom in [*rule.body, rule.head]
                    for term in atom.args if isinstance(term, Variable)})
    reserved = set(reserved_names or set())
    renamed: dict[str, Variable] = {}
    for index, name in enumerate(names):
        candidate = f"?__p06_{serial}_{index}_{name[1:]}"
        while candidate in reserved:
            candidate += "_fresh"
        renamed[name] = Variable(candidate)
        reserved.add(candidate)

    def replace(atom: Predicate) -> Predicate:
        return Predicate(atom.name, tuple(renamed.get(arg.name, arg) if isinstance(arg, Variable) else arg
                                          for arg in atom.args))

    fresh_rule = Rule([replace(atom) for atom in rule.body], replace(rule.head), rule.rule_id, rule.category)
    return fresh_rule, renamed


class BackwardChainingSolver:
    def __init__(self, knowledge_base: KnowledgeBase, max_depth: int = 80, max_steps: int = 20000):
        if max_depth < 1 or max_steps < 1:
            raise ValueError("max_depth and max_steps must be positive integers.")
        self.kb = knowledge_base
        self.max_depth = max_depth
        self.max_steps = max_steps
        self._budget: SearchBudget | None = None
        self._rule_serial = count(1)
        self._reserved_var_names: set[str] = set()

    def _prove_goal(self, goal: Predicate, substitution: Substitution, depth: int
                    ) -> Iterator[tuple[Substitution, ProofNode]]:
        assert self._budget is not None
        self._budget.tick(depth)
        resolved_goal = substitution.apply(goal)

        # Try ground facts first, in Knowledge Base insertion order.
        for fact in self.kb.facts_for(resolved_goal.name):
            self._budget.tick(depth)
            theta = unify(resolved_goal, fact)
            if theta is not None:
                combined = substitution.compose(theta)
                yield combined, ProofNode(goal=goal, source="FACT", matched_fact=fact)

        # Then try each rule with the matching head predicate.
        for original_rule in self.kb.rules_for_head(resolved_goal.name):
            self._budget.tick(depth)
            serial = next(self._rule_serial)
            fresh_rule, renamed = standardize_apart(original_rule, serial, self._reserved_var_names)
            self._reserved_var_names.update(variable.name for variable in renamed.values())
            theta = unify(resolved_goal, fresh_rule.head)
            if theta is None:
                continue
            combined = substitution.compose(theta)
            original_variable_bindings = {
                old_name: renamed[old_name]
                for old_name in renamed
            }
            for final_substitution, children in self._prove_conjunction(
                fresh_rule.body, combined, depth + 1
            ):
                yield final_substitution, ProofNode(
                    goal=goal,
                    source="RULE",
                    rule_id=original_rule.rule_id,
                    rule_bindings=original_variable_bindings,
                    children=children,
                )

    def _prove_conjunction(self, goals: list[Predicate], substitution: Substitution, depth: int
                           ) -> Iterator[tuple[Substitution, list[ProofNode]]]:
        if not goals:
            yield substitution, []
            return
        first, remaining = goals[0], goals[1:]
        for after_first, first_node in self._prove_goal(first, substitution, depth):
            for final_substitution, remaining_nodes in self._prove_conjunction(
                remaining, after_first, depth
            ):
                yield final_substitution, [first_node, *remaining_nodes]

    def solve(self, query: Predicate, query_id: str = "Q-BACKWARD") -> dict:
        started = perf_counter()
        self._budget = SearchBudget(self.max_depth, self.max_steps)
        self._rule_serial = count(1)
        self._reserved_var_names = _variables(query)
        for rule in self.kb.rules:
            self._reserved_var_names.update(
                term.name for atom in [*rule.body, rule.head]
                for term in atom.args if isinstance(term, Variable)
            )
        query_variables = _variables(query)
        answers: list[dict] = []
        seen_substitutions: set[tuple[tuple[str, str], ...]] = set()
        status = "UNKNOWN"
        error = None

        try:
            for final_substitution, root_node in self._prove_goal(query, Substitution(), 0):
                answer_substitution: dict[str, str] = {}
                for variable_name in sorted(query_variables):
                    resolved = final_substitution.apply(Variable(variable_name))
                    if isinstance(resolved, Constant):
                        answer_substitution[variable_name] = resolved.value
                # A query solution is unique by its externally visible substitution.
                unique_key = tuple(sorted(answer_substitution.items()))
                if unique_key in seen_substitutions:
                    continue
                seen_substitutions.add(unique_key)

                used_facts: list[str] = []
                used_rules: list[str] = []
                root_node.collect_used(used_facts, used_rules, final_substitution)
                answers.append({
                    "substitution": answer_substitution,
                    "proof_tree": root_node.to_dict(final_substitution),
                    "used_facts": used_facts,
                    "used_rules": used_rules,
                })
                status = "PROVED"
        except SearchLimitReached as exc:
            # A bounded but incomplete search must not be misreported as UNKNOWN.
            status = "TIMEOUT"
            answers = []
            error = {"code": "SEARCH_BOUND_REACHED", "message": str(exc)}

        elapsed_ms = (perf_counter() - started) * 1000.0
        result = {
            "schema_version": "1.0",
            "query_id": query_id,
            "query": format_predicate(query),
            "strategy": "backward",
            "status": status,
            "answers": answers,
            "execution": {"time_ms": round(elapsed_ms, 4)},
        }
        if error is not None:
            result["error"] = error
        return result


def solve(query: Predicate, knowledge_base: KnowledgeBase, query_id: str = "Q-BACKWARD",
          max_depth: int = 80, max_steps: int = 20000) -> dict:
    return BackwardChainingSolver(knowledge_base, max_depth=max_depth, max_steps=max_steps).solve(query, query_id)
