"""Recursive-descent parser for fact, query and definite Horn rule expressions."""
from __future__ import annotations
from collections.abc import Mapping
from core.term import Variable, Constant
from core.predicate import Predicate
from core.rule import Rule
from .lexer import tokenize, Token, ParseError
from .parser_validator import validate_fact, validate_query, validate_rule


class MiniHornParser:
    def __init__(self, vocabulary: Mapping[str, int] | None = None):
        self.vocabulary = vocabulary
        self._tokens: list[Token] = []
        self._index = 0

    def _start(self, source: str) -> None:
        self._tokens = tokenize(source)
        self._index = 0

    def _current(self) -> Token:
        return self._tokens[self._index]

    def _advance(self) -> Token:
        token = self._current()
        if token.kind != "EOF":
            self._index += 1
        return token

    def _expect(self, kind: str, code: str = "UNEXPECTED_TOKEN") -> Token:
        token = self._current()
        if token.kind != kind:
            raise ParseError(code, f"Expected {kind}, found {token.kind} ({token.value!r}).", token.position)
        return self._advance()

    def _parse_term(self):
        token = self._current()
        if token.kind == "VARIABLE":
            self._advance()
            return Variable(token.value)
        if token.kind == "STRING":
            self._advance()
            if token.value == "":
                raise ParseError("INVALID_TERM", "Quoted constants must not be empty.", token.position)
            return Constant(token.value)
        if token.kind == "IDENT":
            if not token.value[0].isupper():
                raise ParseError("INVALID_TERM", "Unquoted constants must begin with an uppercase letter.", token.position)
            self._advance()
            if self._current().kind == "LPAREN":
                raise ParseError("INVALID_TERM", "Function symbols are not supported in mini-Horn.", self._current().position)
            return Constant(token.value)
        raise ParseError("INVALID_TERM", f"Expected variable or constant, found {token.kind}.", token.position)

    def _parse_atom(self) -> Predicate:
        name_token = self._expect("IDENT", "INVALID_PREDICATE")
        if not name_token.value[0].isupper():
            raise ParseError("INVALID_PREDICATE", "Predicate names must begin with an uppercase letter.", name_token.position)
        self._expect("LPAREN", "MISSING_DELIMITER")
        args = [self._parse_term()]
        while self._current().kind == "COMMA":
            self._advance()
            args.append(self._parse_term())
        self._expect("RPAREN", "MISSING_DELIMITER")
        return Predicate(name_token.value, tuple(args))

    def _expect_end(self) -> None:
        token = self._current()
        if token.kind != "EOF":
            raise ParseError("UNEXPECTED_TOKEN", f"Unexpected trailing token {token.value!r}.", token.position)

    def parse_fact(self, source: str) -> Predicate:
        self._start(source)
        fact = self._parse_atom()
        self._expect_end()
        validate_fact(fact, self.vocabulary)
        return fact

    def parse_query(self, source: str) -> Predicate:
        self._start(source)
        query = self._parse_atom()
        self._expect_end()
        validate_query(query, self.vocabulary)
        return query

    def parse_rule(self, source: str, rule_id: str | None = None, category: str | None = None) -> Rule:
        self._start(source)
        body = [self._parse_atom()]
        while self._current().kind == "AND":
            self._advance()
            body.append(self._parse_atom())
        if self._current().kind != "IMPLIES":
            token = self._current()
            raise ParseError("INVALID_RULE_SHAPE", "Rule must contain '=>' followed by exactly one head atom.", token.position)
        self._advance()
        head = self._parse_atom()
        self._expect_end()
        rule = Rule(body=body, head=head, rule_id=rule_id, category=category)
        validate_rule(rule, self.vocabulary)
        return rule


def parse_fact(source: str, vocabulary: Mapping[str, int] | None = None) -> Predicate:
    return MiniHornParser(vocabulary).parse_fact(source)


def parse_query(source: str, vocabulary: Mapping[str, int] | None = None) -> Predicate:
    return MiniHornParser(vocabulary).parse_query(source)


def parse_rule(source: str, vocabulary: Mapping[str, int] | None = None,
               rule_id: str | None = None, category: str | None = None) -> Rule:
    return MiniHornParser(vocabulary).parse_rule(source, rule_id, category)
