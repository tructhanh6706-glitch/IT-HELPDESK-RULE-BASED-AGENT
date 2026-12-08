"""Alpha-normalized goal keys used by SLD loop detection."""
from __future__ import annotations

from core.predicate import Predicate
from core.term import Variable


def canonical_goal_key(predicate: Predicate) -> str:
    """Return a goal key invariant to variable renaming."""
    variable_ids: dict[str, str] = {}
    parts: list[str] = []
    for term in predicate.args:
        if isinstance(term, Variable):
            if term.name not in variable_ids:
                variable_ids[term.name] = f"?V{len(variable_ids)}"
            parts.append(variable_ids[term.name])
        else:
            parts.append(f"={term.value!r}")
    return f"{predicate.name}/{predicate.arity}:" + "|".join(parts)
