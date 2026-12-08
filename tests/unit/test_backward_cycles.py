import pytest

from core.knowledge_base import KnowledgeBase
from core.vocabulary import Vocabulary
from inference.backward_chaining import solve
from parser.parser import parse_fact, parse_query, parse_rule


@pytest.mark.parametrize("seed, expected", [(False, "UNKNOWN"), (True, "PROVED")])
def test_mutual_recursion(seed, expected):
    kb = KnowledgeBase(Vocabulary({"A": 1, "B": 1}))
    kb.add_rule(parse_rule("A(?x) => B(?x)"))
    kb.add_rule(parse_rule("B(?x) => A(?x)"))
    if seed:
        kb.add_fact(parse_fact("A(PC01)"))
    for query in ("B(PC01)", "B(?device)"):
        result = solve(parse_query(query), kb, max_depth=8)
        assert result["status"] == expected
        assert len(result["answers"]) == int(seed)


def test_left_recursion_preserves_multiple_answers():
    kb = KnowledgeBase(Vocabulary({"Edge": 2, "Reach": 2}))
    kb.add_fact(parse_fact("Edge(A, B)"))
    kb.add_fact(parse_fact("Edge(B, C)"))
    kb.add_rule(parse_rule("Reach(?x, ?z) & Edge(?z, ?y) => Reach(?x, ?y)"))
    kb.add_rule(parse_rule("Edge(?x, ?y) => Reach(?x, ?y)"))
    result = solve(parse_query("Reach(A, ?dest)"), kb, max_depth=8)
    assert result["status"] == "PROVED"
    assert sorted(item["substitution"]["?dest"] for item in result["answers"]) == ["B", "C"]


def test_reused_rule_gets_fresh_variables_for_each_premise():
    kb = KnowledgeBase(Vocabulary({"Edge": 2, "Link": 2, "Path": 2}))
    kb.add_fact(parse_fact("Edge(A, B)"))
    kb.add_fact(parse_fact("Edge(B, C)"))
    kb.add_rule(parse_rule("Edge(?x, ?y) => Link(?x, ?y)", rule_id="R-LINK"))
    kb.add_rule(parse_rule("Link(?x, ?mid) & Link(?mid, ?y) => Path(?x, ?y)", rule_id="R-PATH"))

    result = solve(parse_query("Path(A, ?x)"), kb)

    assert result["status"] == "PROVED"
    assert [answer["substitution"] for answer in result["answers"]] == [{"?x": "C"}]
    children = result["answers"][0]["proof_tree"]["children"]
    assert [(node["rule_id"], node["substitution"]) for node in children] == [
        ("R-LINK", {"?x": "A", "?y": "B"}),
        ("R-LINK", {"?x": "B", "?y": "C"}),
    ]


@pytest.mark.parametrize(
    "second_fact, status, substitutions",
    [
        ("Link(B, C)", "PROVED", [{"?dest": "C"}]),
        ("Link(C, D)", "UNKNOWN", []),
    ],
)
def test_conjunctive_goals_share_the_same_binding(second_fact, status, substitutions):
    kb = KnowledgeBase(Vocabulary({"Link": 2, "Path2": 2}))
    kb.add_fact(parse_fact("Link(A, B)"))
    kb.add_fact(parse_fact(second_fact))
    kb.add_rule(parse_rule("Link(?a, ?mid) & Link(?mid, ?b) => Path2(?a, ?b)"))

    result = solve(parse_query("Path2(A, ?dest)"), kb)

    assert result["status"] == status
    assert [answer["substitution"] for answer in result["answers"]] == substitutions


def test_multiple_proofs_deduplicate_answers_without_losing_distinct_ones():
    kb = KnowledgeBase(Vocabulary({"Gateway": 1, "DNS": 1, "Recommend": 2}))
    kb.add_fact(parse_fact("Gateway(PC01)"))
    kb.add_fact(parse_fact("DNS(PC01)"))
    for rule in [
        "Gateway(?d) => Recommend(?d, RestartRouter)",
        "DNS(?d) => Recommend(?d, RestartRouter)",
        "DNS(?d) => Recommend(?d, CheckDNSSettings)",
    ]:
        kb.add_rule(parse_rule(rule))

    result = solve(parse_query("Recommend(PC01, ?action)"), kb)

    assert result["status"] == "PROVED"
    assert sorted(answer["substitution"]["?action"] for answer in result["answers"]) == [
        "CheckDNSSettings", "RestartRouter"
    ]
