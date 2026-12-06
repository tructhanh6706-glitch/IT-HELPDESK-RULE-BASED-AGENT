"""Proof tree nodes produced by Backward Chaining and serialized to output schema."""
from __future__ import annotations
from dataclasses import dataclass, field
from core.predicate import Predicate
from core.term import Variable, Term, Constant
from core.substitution import Substitution


def format_term(term: Term) -> str:
    if isinstance(term, Variable):
        return term.name
    if isinstance(term, Constant):
        if term.value and term.value[0].isupper() and all(ch.isalnum() or ch == "_" for ch in term.value):
            return term.value
        import json
        return json.dumps(term.value, ensure_ascii=False)
    raise TypeError(f"Unknown term type: {type(term).__name__}")


def format_predicate(predicate: Predicate) -> str:
    return f"{predicate.name}({', '.join(format_term(arg) for arg in predicate.args)})"


@dataclass(slots=True)
class ProofNode:
    goal: Predicate
    source: str
    matched_fact: Predicate | None = None
    rule_id: str | None = None
    rule_bindings: dict[str, Term] = field(default_factory=dict)
    children: list["ProofNode"] = field(default_factory=list)

    def to_dict(self, substitution: Substitution) -> dict:
        payload = {
            "goal": format_predicate(substitution.apply(self.goal)),
            "source": self.source,
            "children": [child.to_dict(substitution) for child in self.children],
        }
        if self.source == "RULE":
            payload["rule_id"] = self.rule_id or "UNKNOWN_RULE"
            payload["substitution"] = {
                name: format_term(substitution.apply(term))
                for name, term in sorted(self.rule_bindings.items())
                if isinstance(substitution.apply(term), Constant)
            }
        return payload

    def collect_used(self, facts: list[str], rules: list[str], substitution: Substitution) -> None:
        # Walk premises before the rule that concludes the parent goal. This keeps
        # used_rules in a natural dependency-to-conclusion order (R01, R02, R03).
        if self.source == "FACT" and self.matched_fact is not None:
            text = format_predicate(substitution.apply(self.matched_fact))
            if text not in facts:
                facts.append(text)
        for child in self.children:
            child.collect_used(facts, rules, substitution)
        if self.source == "RULE" and self.rule_id and self.rule_id not in rules:
            rules.append(self.rule_id)
