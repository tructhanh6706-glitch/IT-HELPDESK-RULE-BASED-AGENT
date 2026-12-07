"""Predicate model; equality and hashing are structural."""
from __future__ import annotations
from dataclasses import dataclass
from .term import Term, Constant


@dataclass(frozen=True, slots=True)
class Predicate:
    name: str
    args: tuple[Term, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Predicate name cannot be empty.")
        object.__setattr__(self, "args", tuple(self.args))
        if not self.args:
            raise ValueError(f"Predicate {self.name} must have at least one argument.")

    @property
    def arity(self) -> int:
        return len(self.args)

    @property
    def is_ground(self) -> bool:
        return all(isinstance(arg, Constant) for arg in self.args)
