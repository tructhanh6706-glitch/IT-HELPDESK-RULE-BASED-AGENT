import pytest
from parser.lexer import tokenize, ParseError
from parser.parser import MiniHornParser

VOCAB = {"NoInternet": 1, "WifiAssociated": 1, "SuspectGatewayIssue": 1,
         "Ticket": 2, "Recommend": 2}
PARSER = MiniHornParser(VOCAB)


def test_tokenizer_handles_symbols_variables_strings_and_whitespace():
    result = tokenize('  A(?device) & B("DNS Primary", PC01) => C(?device)  ')
    assert [token.kind for token in result] == [
        "IDENT", "LPAREN", "VARIABLE", "RPAREN", "AND", "IDENT", "LPAREN",
        "STRING", "COMMA", "IDENT", "RPAREN", "IMPLIES", "IDENT", "LPAREN",
        "VARIABLE", "RPAREN", "EOF"
    ]
    assert next(t for t in result if t.kind == "STRING").value == "DNS Primary"


def test_parse_ground_fact():
    fact = PARSER.parse_fact("Ticket(T1, PC01)")
    assert fact.name == "Ticket" and fact.arity == 2 and fact.is_ground


def test_parse_variable_query():
    query = PARSER.parse_query("Recommend(PC01, ?action)")
    assert query.name == "Recommend"
    assert query.args[1].name == "?action"


def test_parse_multi_premise_rule():
    rule = PARSER.parse_rule(
        "NoInternet(?d) & WifiAssociated(?d) => SuspectGatewayIssue(?d)", "R-test"
    )
    assert len(rule.body) == 2
    assert rule.head.name == "SuspectGatewayIssue"
    assert rule.rule_id == "R-test"


@pytest.mark.parametrize("expression", [
    "NoInternet(?d)",
    "NoInternet(f(PC01))",
    "NoInternet(PC01) | WifiAssociated(PC01)",
    "NoInternet(PC01) => SuspectGatewayIssue(PC01) & WifiAssociated(PC01)",
])
def test_invalid_fact_grammar_is_rejected(expression):
    with pytest.raises(ParseError):
        PARSER.parse_fact(expression)


def test_unsafe_rule_is_rejected():
    with pytest.raises(ParseError, match="UNSAFE_RULE"):
        PARSER.parse_rule("NoInternet(?d) => SuspectGatewayIssue(?x)")


def test_unknown_predicate_and_arity_are_rejected():
    with pytest.raises(ParseError, match="UNKNOWN_PREDICATE"):
        PARSER.parse_query("MissingPredicate(PC01)")
    with pytest.raises(ParseError, match="ARITY_MISMATCH"):
        PARSER.parse_query("Ticket(T1)")
