import pytest
from parser.parser import MiniHornParser
from parser.lexer import ParseError
from core.term import Constant, Variable
from core.predicate import Predicate
from core.rule import Rule
from core.substitution import Substitution
from core.unification import unify, unify_all

VOCAB = {
    "NoInternet": 1, "WifiAssociated": 1, "SuspectGatewayIssue": 1,
    "Ticket": 2, "Recommend": 2, "Pair": 2,
}
PARSER = MiniHornParser(VOCAB)


def test_parser_accepts_ground_facts_and_variable_queries():
    fact = PARSER.parse_fact("Ticket(T1, PC01)")
    query = PARSER.parse_query("Recommend(PC01, ?action)")
    assert fact.is_ground
    assert query.args[1] == Variable("?action")


def test_parser_supports_quoted_constants_and_escaped_whitespace():
    parser = MiniHornParser({"ServerName": 1})
    fact = parser.parse_fact('ServerName("DNS Primary")')
    assert fact.args == (Constant("DNS Primary"),)


def test_parser_rejects_missing_delimiter():
    with pytest.raises(ParseError) as error:
        PARSER.parse_fact("NoInternet(PC01")
    assert error.value.code == "MISSING_DELIMITER"


def test_parser_rejects_unknown_predicate_and_wrong_arity():
    with pytest.raises(ParseError) as unknown:
        PARSER.parse_fact("UnknownThing(PC01)")
    assert unknown.value.code == "UNKNOWN_PREDICATE"
    with pytest.raises(ParseError) as arity:
        PARSER.parse_fact("Ticket(T1)")
    assert arity.value.code == "ARITY_MISMATCH"


def test_parser_rejects_variable_in_fact():
    with pytest.raises(ParseError) as error:
        PARSER.parse_fact("NoInternet(?device)")
    assert error.value.code == "INVALID_FACT"


def test_parser_rejects_unsafe_rule_and_function_symbols():
    with pytest.raises(ParseError) as unsafe:
        PARSER.parse_rule("NoInternet(?d) => Recommend(?d, ?action)")
    assert unsafe.value.code == "UNSAFE_RULE"
    with pytest.raises(ParseError):
        PARSER.parse_fact("NoInternet(f(PC01))")


def test_unification_handles_constant_mismatch_and_predicate_mismatch():
    assert unify(Constant("PC01"), Constant("PC02")) is None
    assert unify(Predicate("NoInternet", (Constant("PC01"),)),
                 Predicate("WifiAssociated", (Constant("PC01"),))) is None
    assert unify(Predicate("Pair", (Constant("A"),)),
                 Predicate("Pair", (Constant("A"), Constant("B")))) is None


def test_mgu_composes_variable_variable_and_constant_constraints():
    theta = unify_all([
        (Variable("?x"), Variable("?y")),
        (Variable("?y"), Constant("PC09")),
    ])
    assert theta is not None
    assert theta.apply(Variable("?x")) == Constant("PC09")
    assert theta.apply(Variable("?y")) == Constant("PC09")


def test_substitution_applies_to_predicates_and_rules():
    theta = Substitution({"?d": Constant("PC03"), "?a": Constant("RestartRouter")})
    atom = Predicate("Recommend", (Variable("?d"), Variable("?a")))
    rule = Rule([Predicate("NoInternet", (Variable("?d"),))], atom, "R-test")
    assert theta.apply(atom) == Predicate("Recommend", (Constant("PC03"), Constant("RestartRouter")))
    applied_rule = theta.apply(rule)
    assert applied_rule.head == theta.apply(atom)
    assert applied_rule.body[0] == Predicate("NoInternet", (Constant("PC03"),))
