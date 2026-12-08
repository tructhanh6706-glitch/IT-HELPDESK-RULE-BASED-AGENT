"""Substitution mapping variables to terms; shared by inference algorithms."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Mapping
from .term import Term, Variable, Constant
from .predicate import Predicate
from .rule import Rule


@dataclass
class Substitution:
    mapping: dict[str, Term] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.mapping = dict(self.mapping)

    def apply(self, value: Term | Predicate | Rule):
        if isinstance(value, Constant):
            return value
        if isinstance(value, Variable):
            current: Term = value
            seen: set[str] = set()
            while isinstance(current, Variable) and current.name in self.mapping:
                if current.name in seen:
                    break
                seen.add(current.name)
                current = self.mapping[current.name]
            if isinstance(current, Variable) and current.name not in seen and current.name in self.mapping:
                return self.apply(current)
            return current
        if isinstance(value, Predicate):
            return Predicate(value.name, tuple(self.apply(arg) for arg in value.args))
        if isinstance(value, Rule):
            return Rule([self.apply(atom) for atom in value.body], self.apply(value.head), value.rule_id, value.category)
        raise TypeError(f"Unsupported substitution target: {type(value).__name__}")

    def compose(self, extension: "Substitution") -> "Substitution":
        """Return the accumulated substitution after applying `extension`.

        Intended for SLD: current.compose(theta_from_next_unification).
        """
        merged: dict[str, Term] = {}
        for name, term in self.mapping.items():
            merged[name] = extension.apply(term)
        for name, term in extension.mapping.items():
            if name not in merged:
                merged[name] = extension.apply(term)
        normalized = Substitution(merged)
        normalized.mapping = {name: normalized.apply(term) for name, term in normalized.mapping.items()}
        return normalized

    def restrict(self, variable_names: set[str]) -> "Substitution":
        return Substitution({name: self.apply(Variable(name)) for name in variable_names if name in self.mapping})

    def to_strings(self, only_names: set[str] | None = None) -> dict[str, str]:
        result: dict[str, str] = {}
        for name in sorted(self.mapping):
            if only_names is not None and name not in only_names:
                continue
            resolved = self.apply(Variable(name))
            if isinstance(resolved, Constant):
                result[name] = resolved.value
        return result

    def __bool__(self) -> bool:
        return bool(self.mapping)
