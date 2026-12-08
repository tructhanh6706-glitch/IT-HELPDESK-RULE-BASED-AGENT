"""Depth-first SLD-style Backward Chaining with loop and resource controls."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from itertools import count
from typing import Iterator

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Variable, Constant
from core.substitution import Substitution
from core.unification import unify
from core.standardize import standardize_apart as _standardize_apart
from explanation.proof_tree import ProofNode, format_predicate, format_term


class SearchLimitReached(RuntimeError):
    """Raised when an explicitly configured SLD depth/step bound is reached."""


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


def standardize_apart(rule: Rule, serial: int, reserved_names: set[str] | None = None):
    """Compatibility export; shared helper is implemented in core.standardize."""
    return _standardize_apart(rule, serial, reserved_names)


def _canonical_goal_key(predicate: Predicate) -> str:
    """Alpha-normalized goal key so renamed variants are recognized as loops."""
    variable_ids: dict[str, str] = {}
    parts: list[str] = []
    for term in predicate.args:
        if isinstance(term, Variable):
            if term.name not in variable_ids:
                variable_ids[term.name] = f"?V{len(variable_ids)}"
            parts.append(variable_ids[term.name])
        else:
            parts.append(f"={term.value!r}")
    return f"{predicate.name}/{predicate.arity}:" + "|".join(parts)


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
        self._trace_events: list[dict] = []
        self._loop_pruned = 0

    def _trace(self, event: str, goal: Predicate, outcome: str, depth: int,
               candidate: str | None = None, rule_id: str | None = None,
               substitution: Substitution | None = None, message: str | None = None) -> None:
        item = {
            "event": event,
            "goal": format_predicate(goal),
            "outcome": outcome,
            "depth": depth,
        }
        if candidate is not None:
            item["candidate"] = candidate
        if rule_id is not None:
            item["rule_id"] = rule_id
        if substitution:
            values = {}
            for name in sorted(substitution.mapping):
                value = substitution.apply(Variable(name))
                if isinstance(value, Constant):
                    values[name] = value.value
            if values:
                item["substitution"] = values
        if message:
            item["message"] = message
        self._trace_events.append(item)

    def _prove_goal(
        self,
        goal: Predicate,
        substitution: Substitution,
        depth: int,
        active_path: frozenset[str],
    ) -> Iterator[tuple[Substitution, ProofNode]]:
        assert self._budget is not None
        self._budget.tick(depth)
        resolved_goal = substitution.apply(goal)
        goal_key = _canonical_goal_key(resolved_goal)
        if goal_key in active_path:
            self._loop_pruned += 1
            self._trace("LOOP_DETECTED", resolved_goal, "PRUNED", depth,
                        message="Goal already exists on the current proof path.")
            return
        next_path = active_path | {goal_key}

        # Try ground facts first, retaining the first-order list order.
        for fact in self.kb.facts_for(resolved_goal.name):
            self._budget.tick(depth)
            theta = unify(resolved_goal, fact)
            outcome = "MATCH" if theta is not None else "NO_MATCH"
            self._trace("FACT_CANDIDATE", resolved_goal, outcome, depth,
                        candidate=format_predicate(fact), substitution=theta)
            if theta is not None:
                combined = substitution.compose(theta)
                yield combined, ProofNode(goal=goal, source="FACT", matched_fact=fact)

        # Then try each matching rule head. Each application has fresh variables.
        for original_rule in self.kb.rules_for_head(resolved_goal.name):
            self._budget.tick(depth)
            serial = next(self._rule_serial)
            fresh_rule, renamed = standardize_apart(original_rule, serial, self._reserved_var_names)
            self._reserved_var_names.update(variable.name for variable in renamed.values())
            theta = unify(resolved_goal, fresh_rule.head)
            outcome = "HEAD_MATCH" if theta is not None else "NO_MATCH"
            self._trace("RULE_CANDIDATE", resolved_goal, outcome, depth,
                        candidate=format_predicate(fresh_rule.head), rule_id=original_rule.rule_id,
                        substitution=theta)
            if theta is None:
                continue
            combined = substitution.compose(theta)
            original_variable_bindings = {old_name: renamed[old_name] for old_name in renamed}
            branch_proved = False
            body_description = " & ".join(format_predicate(atom) for atom in fresh_rule.body)
            for final_substitution, children in self._prove_conjunction(
                fresh_rule.body, combined, depth + 1, next_path
            ):
                branch_proved = True
                self._trace("RULE_BRANCH", resolved_goal, "PROVED", depth,
                            candidate=body_description, rule_id=original_rule.rule_id,
                            substitution=final_substitution)
                yield final_substitution, ProofNode(
                    goal=goal,
                    source="RULE",
                    rule_id=original_rule.rule_id,
                    rule_bindings=original_variable_bindings,
                    children=children,
                )
            if not branch_proved:
                self._trace("RULE_BRANCH", resolved_goal, "FAILED", depth,
                            candidate=body_description, rule_id=original_rule.rule_id,
                            substitution=combined,
                            message="The rule head unified, but its body had no complete proof.")

    def _prove_conjunction(
        self,
        goals: list[Predicate],
        substitution: Substitution,
        depth: int,
        active_path: frozenset[str],
    ) -> Iterator[tuple[Substitution, list[ProofNode]]]:
        if not goals:
            yield substitution, []
            return
        first, remaining = goals[0], goals[1:]
        for after_first, first_node in self._prove_goal(first, substitution, depth, active_path):
            for final_substitution, remaining_nodes in self._prove_conjunction(
                remaining, after_first, depth, active_path
            ):
                yield final_substitution, [first_node, *remaining_nodes]

    def solve(self, query: Predicate, query_id: str = "Q-BACKWARD") -> dict:
        started = perf_counter()
        self._budget = SearchBudget(self.max_depth, self.max_steps)
        self._rule_serial = count(1)
        self._trace_events = []
        self._loop_pruned = 0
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
            for final_substitution, root_node in self._prove_goal(query, Substitution(), 0, frozenset()):
                answer_substitution: dict[str, str] = {}
                for variable_name in sorted(query_variables):
                    resolved = final_substitution.apply(Variable(variable_name))
                    if isinstance(resolved, Constant):
                        answer_substitution[variable_name] = resolved.value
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
            "execution": {
                "time_ms": round(elapsed_ms, 4),
                "metrics": {"steps": self._budget.steps, "loop_pruned": self._loop_pruned},
            },
            "trace": self._trace_events,
        }
        if error is not None:
            result["error"] = error
        return result


def solve(query: Predicate, knowledge_base: KnowledgeBase, query_id: str = "Q-BACKWARD",
          max_depth: int = 80, max_steps: int = 20000) -> dict:
    return BackwardChainingSolver(knowledge_base, max_depth=max_depth, max_steps=max_steps).solve(query, query_id)
