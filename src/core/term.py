"""Immutable Term model shared by the P06 parser and inference modules."""
from __future__ import annotations
from dataclasses import dataclass
from typing import TypeAlias
from core.exceptions import InvalidTermError


@dataclass(frozen=True, slots=True)
class Variable:
    """Logic variable. Its stored name includes the leading question mark."""
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or len(self.name) < 2 or not self.name.startswith("?"):
            raise InvalidTermError("Variable name must start with '?' and contain an identifier.")


@dataclass(frozen=True, slots=True)
class Constant:
    """Ground constant. Quoting is removed by the lexer/parser."""
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or self.value == "":
            raise InvalidTermError("Constant value must be a non-empty string.")


Term: TypeAlias = Variable | Constant


def is_ground_term(term: Term) -> bool:
    return isinstance(term, Constant)
