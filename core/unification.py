"""First-order unification helper used by SLD in Phase 3.

The dedicated TV2 Phase-4 work can extend this shared implementation with a full
unit-test matrix and standardize-apart integration for all inference strategies.
"""
from __future__ import annotations
from .term import Term, Variable, Constant
from .predicate import Predicate
from .substitution import Substitution


def _walk(term: Term, mapping: dict[str, Term]) -> Term:
    seen: set[str] = set()
    while isinstance(term, Variable) and term.name in mapping and term.name not in seen:
        seen.add(term.name)
        term = mapping[term.name]
    return term


def _occurs(variable_name: str, term: Term, mapping: dict[str, Term]) -> bool:
    term = _walk(term, mapping)
    return isinstance(term, Variable) and term.name == variable_name


def _unify_terms(left: Term, right: Term, mapping: dict[str, Term]) -> bool:
    left = _walk(left, mapping)
    right = _walk(right, mapping)
    if left == right:
        return True
    if isinstance(left, Variable):
        if _occurs(left.name, right, mapping):
            return False
        mapping[left.name] = right
        return True
    if isinstance(right, Variable):
        if _occurs(right.name, left, mapping):
            return False
        mapping[right.name] = left
        return True
    return isinstance(left, Constant) and isinstance(right, Constant) and left.value == right.value


def unify(left: Term | Predicate, right: Term | Predicate) -> Substitution | None:
    """Return an MGU-like substitution, or None when terms cannot be unified."""
    mapping: dict[str, Term] = {}
    if isinstance(left, Predicate) and isinstance(right, Predicate):
        if left.name != right.name or left.arity != right.arity:
            return None
        pairs = zip(left.args, right.args)
    elif isinstance(left, (Variable, Constant)) and isinstance(right, (Variable, Constant)):
        pairs = [(left, right)]
    else:
        return None
    for a, b in pairs:
        if not _unify_terms(a, b, mapping):
            return None
    substitution = Substitution(mapping)
    substitution.mapping = {name: substitution.apply(term) for name, term in substitution.mapping.items()}
    return substitution
