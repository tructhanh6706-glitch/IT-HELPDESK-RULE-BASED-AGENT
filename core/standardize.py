"""Helpers for giving rule variables a fresh scope on every application."""
from __future__ import annotations

from core.predicate import Predicate
from core.rule import Rule
from core.term import Variable


def standardize_apart(
    rule: Rule,
    serial: int,
    reserved_names: set[str] | None = None,
) -> tuple[Rule, dict[str, Variable]]:
    """Return a rule copy whose variables cannot capture reserved names."""
    names = sorted(
        {
            term.name
            for atom in [*rule.body, rule.head]
            for term in atom.args
            if isinstance(term, Variable)
        }
    )
    reserved = set(reserved_names or ())
    renamed: dict[str, Variable] = {}
    for index, name in enumerate(names):
        candidate = f"?__p06_{serial}_{index}_{name[1:]}"
        while candidate in reserved:
            candidate += "_fresh"
        renamed[name] = Variable(candidate)
        reserved.add(candidate)

    def replace(atom: Predicate) -> Predicate:
        return Predicate(
            atom.name,
            tuple(renamed.get(arg.name, arg) if isinstance(arg, Variable) else arg for arg in atom.args),
        )

    fresh_rule = Rule([replace(atom) for atom in rule.body], replace(rule.head), rule.rule_id, rule.category)
    return fresh_rule, renamed
