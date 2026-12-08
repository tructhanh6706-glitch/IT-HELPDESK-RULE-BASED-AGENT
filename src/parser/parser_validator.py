"""Semantic validators separate syntax, vocabulary, arity and rule safety."""
from __future__ import annotations
from collections.abc import Mapping
from core.predicate import Predicate
from core.rule import Rule
from core.term import Variable
from .lexer import ParseError


def validate_predicate(predicate: Predicate, vocabulary: Mapping[str, int] | None = None) -> None:
    if vocabulary is None:
        return
    if predicate.name not in vocabulary:
        raise ParseError("UNKNOWN_PREDICATE", f"Predicate {predicate.name!r} is not in the vocabulary.")
    expected = vocabulary[predicate.name]
    if predicate.arity != expected:
        raise ParseError("ARITY_MISMATCH", f"{predicate.name} expects arity {expected}, got {predicate.arity}.")


def validate_fact(fact: Predicate, vocabulary: Mapping[str, int] | None = None) -> None:
    validate_predicate(fact, vocabulary)
    variables = [term.name for term in fact.args if isinstance(term, Variable)]
    if variables:
        raise ParseError("INVALID_FACT", f"Fact must be ground; found variable(s): {', '.join(variables)}.")


def validate_query(query: Predicate, vocabulary: Mapping[str, int] | None = None) -> None:
    validate_predicate(query, vocabulary)


def validate_rule(rule: Rule, vocabulary: Mapping[str, int] | None = None) -> None:
    for atom in [*rule.body, rule.head]:
        validate_predicate(atom, vocabulary)
    body_vars = {term.name for atom in rule.body for term in atom.args if isinstance(term, Variable)}
    head_vars = {term.name for term in rule.head.args if isinstance(term, Variable)}
    unsafe = sorted(head_vars - body_vars)
    if unsafe:
        raise ParseError("UNSAFE_RULE", f"Head variable(s) must also occur in the body: {', '.join(unsafe)}.")
