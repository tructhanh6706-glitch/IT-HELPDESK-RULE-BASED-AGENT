"""First-order unification for the function-free mini-Horn term language."""
"""First-order MGU unification for the mini-Horn term and predicate model."""
from __future__ import annotations
from collections.abc import Iterable
from .term import Term, Variable, Constant
from .predicate import Predicate
from .substitution import Substitution


def _walk(term: Term, mapping: dict[str, Term]) -> Term:
    visited: set[str] = set()
    while isinstance(term, Variable) and term.name in mapping and term.name not in visited:
        visited.add(term.name)
        term = mapping[term.name]
    return term


def _occurs(variable_name: str, term: Term, mapping: dict[str, Term]) -> bool:
    """Occurs check; for the current no-function-symbol language a term is atomic."""
    resolved = _walk(term, mapping)
    return isinstance(resolved, Variable) and resolved.name == variable_name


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
    """Return a most-general unifier (MGU), or ``None`` if unification fails.

    Supported values are individual Term objects and Predicate objects. A
    predicate pair must have the same name and arity.
    """
    """Return a most-general unifier, or None when the inputs cannot unify."""
    mapping: dict[str, Term] = {}
    if isinstance(left, Predicate) and isinstance(right, Predicate):
        if left.name != right.name or left.arity != right.arity:
            return None
        pairs = list(zip(left.args, right.args))
    elif isinstance(left, (Variable, Constant)) and isinstance(right, (Variable, Constant)):
        pairs = [(left, right)]
    else:
        return None

    mapping: dict[str, Term] = {}
    for first, second in pairs:
        if not _unify_terms(first, second, mapping):
            return None

    result = Substitution(mapping)
    # Normalize chains such as ?x -> ?y -> PC01.
    result.mapping = {name: result.apply(term) for name, term in result.mapping.items()}
    return result


def unify_all(pairs: Iterable[tuple[Term | Predicate, Term | Predicate]]) -> Substitution | None:
    """Unify a sequence of pairs, composing each newly found MGU."""
    accumulated = Substitution()
    for left, right in pairs:
        theta = unify(accumulated.apply(left), accumulated.apply(right))
        if theta is None:
            return None
        accumulated = accumulated.compose(theta)
    return accumulated
