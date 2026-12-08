"""Forward-chaining derivation provenance records."""
from __future__ import annotations


class Derivation(dict):
    """Mapping-style provenance record with attribute access for callers."""

    def __init__(self, rule_id: str, premises: list[str], substitution: dict[str, str],
                 rule_index: int | None = None):
        super().__init__(rule_id=rule_id, premises=list(premises), substitution=dict(substitution))
        self.rule_index = rule_index

    @property
    def rule_id(self) -> str:
        return self["rule_id"]

    @property
    def premises(self) -> tuple[str, ...]:
        return tuple(self["premises"])

    @property
    def substitution(self) -> dict[str, str]:
        return self["substitution"]
