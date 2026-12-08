"""Predicate vocabulary and arity lookup."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Mapping


class Vocabulary:
    def __init__(self, arities: Mapping[str, int]):
        cleaned: dict[str, int] = {}
        for name, arity in arities.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Vocabulary predicate names must be non-empty strings.")
            if not isinstance(arity, int) or arity < 1:
                raise ValueError(f"Invalid arity for {name}: {arity!r}")
            cleaned[name] = arity
        self._arities = cleaned

    @classmethod
    def from_json(cls, path: str | Path) -> "Vocabulary":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        items = payload.get("predicates", [])
        return cls({item["name"]: item["arity"] for item in items})

    def arity_of(self, predicate_name: str) -> int:
        try:
            return self._arities[predicate_name]
        except KeyError as exc:
            raise KeyError(f"UNKNOWN_PREDICATE: {predicate_name}") from exc

    def contains(self, predicate_name: str) -> bool:
        return predicate_name in self._arities

    def as_dict(self) -> dict[str, int]:
        return dict(self._arities)

    def __len__(self) -> int:
        return len(self._arities)
