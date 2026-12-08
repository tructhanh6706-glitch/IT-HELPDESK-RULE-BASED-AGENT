"""Proof tree nodes produced by Forward/Backward Chaining and serialized to schema."""
from __future__ import annotations
from core.predicate import Predicate
from core.term import Variable, Term, Constant


def format_term(term: Term) -> str:
    if isinstance(term, Variable):
        return term.name
    if isinstance(term, Constant):
        if term.value and term.value[0].isupper() and all(ch.isalnum() or ch == "_" for ch in term.value):
            return term.value
        import json
        return json.dumps(term.value, ensure_ascii=False)
    raise TypeError(f"Unknown term type: {type(term).__name__}")


def format_predicate(predicate: Predicate) -> str:
    return f"{predicate.name}({', '.join(format_term(arg) for arg in predicate.args)})"


