"""Definite Horn rule model: a non-empty conjunction and exactly one head."""
from __future__ import annotations
from dataclasses import dataclass, field
from .predicate import Predicate


@dataclass(slots=True)
class Rule:
    body: list[Predicate]
    head: Predicate
    rule_id: str | None = None
    category: str | None = None

    def __post_init__(self) -> None:
        self.body = list(self.body)
        if not self.body:
            raise ValueError("A definite Horn rule must have a non-empty body.")
        if not isinstance(self.head, Predicate):
            raise TypeError("Rule head must be a Predicate.")
        if not all(isinstance(item, Predicate) for item in self.body):
            raise TypeError("Every rule body item must be a Predicate.")
