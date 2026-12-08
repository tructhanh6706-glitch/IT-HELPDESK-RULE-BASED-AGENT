"""Depth-first SLD-style Backward Chaining with loop and resource controls."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from itertools import count, product
from typing import Callable, Iterator

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Variable, Constant
from core.substitution import Substitution
from core.unification import unify
from core.standardize import standardize_apart as _standardize_apart
from core.term import Variable, Constant
from core.substitution import Substitution
from core.unification import unify
from core.standardize import standardize_apart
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
    def __init__(self, knowledge_base: KnowledgeBase, max_depth: int = 80, max_steps: int = 20000,
                 *, trace: Callable[[dict], None] | None = None):
        if max_depth < 1 or max_steps < 1:
            raise ValueError("max_depth and max_steps must be positive integers.")
        self.kb = knowledge_base
        self.max_depth = max_depth
        self.max_steps = max_steps
        self.trace = trace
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
        self._recursive_predicates: set[str] = set()
        self._constants: tuple[Constant, ...] = ()

    def _prepare_recursion(self) -> None:
        dependencies: dict[str, set[str]] = {}
        constants: dict[str, Constant] = {}
        for fact in self.kb.facts:
            for term in fact.args:
                if isinstance(term, Constant):
                    constants[term.value] = term
        for rule in self.kb.rules:
            dependencies.setdefault(rule.head.name, set()).update(atom.name for atom in rule.body)
            for atom in [rule.head, *rule.body]:
                for term in atom.args:
                    if isinstance(term, Constant):
                        constants[term.value] = term
        self._constants = tuple(constants.values())
        self._recursive_predicates = set()
        for name, children in dependencies.items():
            pending = list(children)
            seen: set[str] = set()
            while pending:
                child = pending.pop()
                if child == name:
                    self._recursive_predicates.add(name)
                    break
                if child not in seen:
                    seen.add(child)
                    pending.extend(dependencies.get(child, ()))

    def _prove_goal(self, goal: Predicate, substitution: Substitution, depth: int,
                    ancestors: frozenset[Predicate] = frozenset()
                    ) -> Iterator[tuple[Substitution, ProofNode]]:
        assert self._budget is not None
        resolved_goal = substitution.apply(goal)
        goal_key = _canonical_goal_key(resolved_goal)
        if goal_key in active_path:
            self._loop_pruned += 1
            self._trace("LOOP_DETECTED", resolved_goal, "PRUNED", depth,
                        message="Goal already exists on the current proof path.")
            return
        next_path = active_path | {goal_key}
        if resolved_goal.name in self._recursive_predicates:
            if not resolved_goal.is_ground:
                # Ground recursive calls over the finite KB domain. Cutting repeated
                # variable-shaped goals directly would lose left-recursive answers.
                variables = sorted(_variables(resolved_goal))
                for values in product(self._constants, repeat=len(variables)):
                    self._budget.tick(depth)
                    bindings = Substitution(dict(zip(variables, values)))
                    yield from self._prove_goal(goal, substitution.compose(bindings), depth, ancestors)
                return
            if resolved_goal in ancestors:
                if self.trace is not None:
                    self.trace({"event": "cycle_pruned", "goal": format_predicate(resolved_goal), "depth": depth})
                return
            ancestors = ancestors | {resolved_goal}
        self._budget.tick(depth)

        # Try ground facts first, retaining the first-order list order.
        for fact in self.kb.facts_for(resolved_goal.name):
            self._budget.tick(depth)
            theta = unify(resolved_goal, fact)
            outcome = "MATCH" if theta is not None else "NO_MATCH"
            self._trace("FACT_CANDIDATE", resolved_goal, outcome, depth,
                        candidate=format_predicate(fact), substitution=theta)
            if self.trace is not None:
                self.trace({"event": "fact_attempt", "goal": format_predicate(resolved_goal),
                            "fact": format_predicate(fact), "depth": depth, "matched": theta is not None})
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
            if self.trace is not None:
                self.trace({"event": "rule_attempt", "goal": format_predicate(resolved_goal),
                            "rule_id": original_rule.rule_id, "depth": depth, "matched": theta is not None,
                            "premises": [format_predicate(theta.apply(atom)) for atom in fresh_rule.body]
                            if theta is not None else [],
                            "substitution": {name: format_term(theta.apply(term))
                                             for name, term in renamed.items()}
                            if theta is not None else {}})
            if theta is None:
                continue
            combined = substitution.compose(theta)
            original_variable_bindings = {
                old_name: renamed[old_name]
                for old_name in renamed
            }
            proved_body = False
            for final_substitution, children in self._prove_conjunction(
                fresh_rule.body, combined, depth + 1, ancestors
            ):
                proved_body = True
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
            if self.trace is not None and not proved_body:
                self.trace({"event": "backtrack", "reason": "unproved_premises",
                            "goal": format_predicate(resolved_goal), "depth": depth,
                            "rule_id": original_rule.rule_id})

    def _prove_conjunction(self, goals: list[Predicate], substitution: Substitution, depth: int,
                           ancestors: frozenset[Predicate]
                           ) -> Iterator[tuple[Substitution, list[ProofNode]]]:
        if not goals:
            yield substitution, []
            return
        first, remaining = goals[0], goals[1:]
        for after_first, first_node in self._prove_goal(first, substitution, depth, active_path):
            for final_substitution, remaining_nodes in self._prove_conjunction(
                remaining, after_first, depth, active_path
        for after_first, first_node in self._prove_goal(first, substitution, depth, ancestors):
            for final_substitution, remaining_nodes in self._prove_conjunction(
                remaining, after_first, depth, ancestors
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
            self._prepare_recursion()
            for final_substitution, root_node in self._prove_goal(query, Substitution(), 0):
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
                if self.trace is not None:
                    self.trace({"event": "answer", "substitution": answer_substitution.copy(),
                                "used_facts": used_facts.copy(), "used_rules": used_rules.copy()})
        except SearchLimitReached as exc:
            status = "TIMEOUT"
            answers = []
            error = {"code": "SEARCH_BOUND_REACHED", "message": str(exc)}
        except MemoryError:
            status = "OUT_OF_MEMORY"
            answers.clear()
            error = {"code": "OUT_OF_MEMORY", "message": "Inference could not allocate memory."}
        if self.trace is not None:
            self.trace({"event": "finished", "status": status, "answer_count": len(answers)})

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
