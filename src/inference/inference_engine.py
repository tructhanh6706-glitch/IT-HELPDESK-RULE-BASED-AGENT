"""Shared FC/BC facade returning the same QueryResult JSON contract."""
from __future__ import annotations
from math import isfinite
from time import perf_counter
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.term import Variable, Constant
from core.substitution import Substitution
from core.unification import unify
from explanation.proof_tree import format_predicate
from inference.backward_chaining import BackwardChainingSolver
from inference.forward_chaining import run_forward_chaining, ForwardChainingResult, ForwardLimitReached


def _collect_forward_proof(fact: Predicate, fc: ForwardChainingResult,
                           lookup: dict[str, Predicate], path: frozenset[Predicate] = frozenset()):
    """Build one finite proof tree for a closure fact; avoid cyclic provenance paths."""
    if fact in fc.base_facts:
        return {"goal": format_predicate(fact), "source": "FACT", "children": []}
    if fact in path:
        return None

    next_path = path | {fact}
    for derivation in fc.provenance_for(fact):
        children = []
        valid = True
        for premise_text in derivation["premises"]:
            premise = lookup.get(premise_text)
            if premise is None:
                valid = False
                break
            child = _collect_forward_proof(premise, fc, lookup, next_path)
            if child is None:
                valid = False
                break
            children.append(child)
        if valid:
            return {
                "goal": format_predicate(fact),
                "source": "RULE",
                "rule_id": derivation["rule_id"],
                "substitution": derivation.get("substitution", {}),
                "children": children,
            }
    return None


def _collect_forward_usage(node: dict, used_facts: list[str], used_rules: list[str]) -> None:
    if node["source"] == "FACT" and node["goal"] not in used_facts:
        used_facts.append(node["goal"])
    for child in node.get("children", []):
        _collect_forward_usage(child, used_facts, used_rules)
    rule_id = node.get("rule_id")
    if rule_id and rule_id not in used_rules:
        used_rules.append(rule_id)


class InferenceEngine:
    """Dispatch a parsed Predicate query to FC or BC and normalize output."""
    def __init__(self, knowledge_base: KnowledgeBase, max_depth: int = 80,
                 max_steps: int = 20000, max_time_ms: float = 5000):
        self.kb = knowledge_base
        self.max_depth = max_depth
        self.max_steps = max_steps
        if max_depth < 1 or max_steps < 1 or not isfinite(max_time_ms) or max_time_ms <= 0:
            raise ValueError("max_depth, max_steps and max_time_ms must be positive.")
        self.max_time_ms = max_time_ms

    def add_fact(self, fact: Predicate) -> bool:
        """Update the shared KB; return False when the fact already exists."""
        return self.kb.add_fact(fact)

    def run(self, query: Predicate, strategy: str = "backward", query_id: str = "Q-1") -> dict:
        normalized_strategy = strategy.strip().lower()
        strategy_name = (
            "forward"
            if normalized_strategy in {"fc", "forward", "forward_chaining"}
            else "backward"
        )
        started = perf_counter()
        try:
            return self._run(query, strategy, query_id)
        except MemoryError:
            return self._limited_result(query, query_id, strategy_name, "OUT_OF_MEMORY",
                                        "Inference could not allocate memory.", {}, started)

    def _run(self, query: Predicate, strategy: str, query_id: str) -> dict:
        normalized_strategy = strategy.strip().lower()
        if normalized_strategy in {"bc", "backward", "backward_chaining"}:
            return BackwardChainingSolver(
                self.kb, max_depth=self.max_depth, max_steps=self.max_steps,
                max_time_ms=self.max_time_ms,
            ).solve(query, query_id)
        if normalized_strategy not in {"fc", "forward", "forward_chaining"}:
            raise ValueError("INVALID_STRATEGY: choose 'forward' or 'backward'.")

        started = perf_counter()
        try:
            closure = run_forward_chaining(
                self.kb, max_steps=self.max_steps, max_time_ms=self.max_time_ms
            )
        except ForwardLimitReached as exc:
            return self._limited_result(query, query_id, "forward", exc.code,
                                        str(exc), exc.metrics.to_dict(), started)
        except MemoryError:
            return self._limited_result(query, query_id, "forward", "OUT_OF_MEMORY",
                                        "Inference could not allocate memory.", {}, started)
        query_variables = {arg.name for arg in query.args if isinstance(arg, Variable)}
        fact_lookup = {format_predicate(fact): fact for fact in closure.facts}
        answers: list[dict] = []
        seen: set[tuple[tuple[str, str], ...]] = set()
        trace: list[dict] = []

        for fact, derivations in closure.provenance.items():
            for derivation in derivations:
                trace.append({
                    "event": "FACT_DERIVED",
                    "goal": format_predicate(fact),
                    "outcome": "DERIVED",
                    "candidate": " & ".join(derivation["premises"]),
                    "rule_id": derivation["rule_id"],
                    "substitution": derivation.get("substitution", {}),
                    "depth": 0,
                })

        for fact in closure.facts:
            if fact.name != query.name:
                continue
            theta = unify(query, fact)
            if theta is None:
                continue
            external_substitution: dict[str, str] = {}
            for variable_name in sorted(query_variables):
                value = theta.apply(Variable(variable_name))
                if isinstance(value, Constant):
                    external_substitution[variable_name] = value.value
            unique_key = tuple(sorted(external_substitution.items()))
            if unique_key in seen:
                continue
            seen.add(unique_key)

            proof = _collect_forward_proof(fact, closure, fact_lookup)
            if proof is None:
                continue
            used_facts: list[str] = []
            used_rules: list[str] = []
            _collect_forward_usage(proof, used_facts, used_rules)
            answers.append({
                "substitution": external_substitution,
                "proof_tree": proof,
                "used_facts": used_facts,
                "used_rules": used_rules,
            })

        elapsed_ms = (perf_counter() - started) * 1000.0
        if elapsed_ms > self.max_time_ms:
            return self._limited_result(query, query_id, "forward", "TIME_LIMIT_REACHED",
                                        f"Maximum inference time ({self.max_time_ms:g} ms) reached.",
                                        closure.metrics.to_dict(), started)
        return {
            "schema_version": "1.0",
            "query_id": query_id,
            "query": format_predicate(query),
            "strategy": "forward",
            "status": "PROVED" if answers else "UNKNOWN",
            "answers": answers,
            "execution": {
                "time_ms": round(elapsed_ms, 4),
                "metrics": closure.metrics.to_dict(),
            },
            "trace": trace,
        }

    @staticmethod
    def _limited_result(query: Predicate, query_id: str, strategy: str, code: str,
                        message: str, metrics: dict, started: float) -> dict:
        status = "OUT_OF_MEMORY" if code == "OUT_OF_MEMORY" else "TIMEOUT"
        return {
            "schema_version": "1.0",
            "query_id": query_id,
            "query": format_predicate(query),
            "strategy": strategy,
            "status": status,
            "answers": [],
            "execution": {
                "time_ms": round((perf_counter() - started) * 1000.0, 4),
                "metrics": metrics,
            },
            "error": {"code": code, "message": message},
            "trace": [],
        }
