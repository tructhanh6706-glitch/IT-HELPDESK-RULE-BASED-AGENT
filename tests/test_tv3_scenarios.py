import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from core.knowledge_base import KnowledgeBase
from core.vocabulary import Vocabulary
from inference.backward_chaining import BackwardChainingSolver
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = json.loads((ROOT / "data/scenarios/all_scenarios.json").read_text(encoding="utf-8"))["scenarios"]
SCHEMA = Draft202012Validator(
    json.loads((ROOT / "schemas/output.schema.json").read_text(encoding="utf-8"))
)


def rule_depth(node):
    return int(node["source"] == "RULE") + max(
        (rule_depth(child) for child in node["children"]), default=0
    )


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario["id"])
def test_ticket_scenario(scenario):
    base = load_knowledge_base(ROOT)
    kb = KnowledgeBase(base.vocabulary)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    for rule in base.rules:
        kb.add_rule(rule)
    for fact in scenario["facts"]:
        kb.add_fact(parser.parse_fact(fact))
    for rule in scenario.get("additional_rules", []):
        kb.add_rule(parser.parse_rule(rule["expression"], rule["id"]))
    query_spec = scenario["query"]
    expected = scenario["expected"]
    query = parser.parse_query(query_spec["expression"])
    if query_spec["strategy"] == "forward":
        closure = run_forward_chaining(kb)
        assert closure.proves(query)
        if expected.get("fact_must_not_be_duplicated"):
            assert closure.facts.count(query) == 1
        return

    trace = []
    result = BackwardChainingSolver(kb, trace=trace.append).solve(query, query_spec["id"])
    SCHEMA.validate(result)
    assert result["status"] == expected["status"]
    assert trace[-1]["status"] == result["status"]
    answers = result["answers"]
    if "substitutions" in expected:
        actual = [answer["substitution"] for answer in answers]
        assert sorted(map(sorted_items, actual)) == sorted(map(sorted_items, expected["substitutions"]))
    if "answer_count" in expected:
        assert len(answers) == expected["answer_count"]
    if "proof_rules" in expected:
        assert set(expected["proof_rules"]) <= {rule for a in answers for rule in a["used_rules"]}
    if "minimum_rule_depth" in expected:
        assert max(rule_depth(a["proof_tree"]) for a in answers) >= expected["minimum_rule_depth"]
    if scenario["id"] == "SC11":
        assert any(event["event"] == "cycle_pruned" for event in trace)


def sorted_items(substitution):
    return sorted(substitution.items())


def test_trace_records_failed_body_before_trying_next_rule():
    parser = MiniHornParser()
    kb = KnowledgeBase(Vocabulary({"Missing": 1, "Known": 1, "Answer": 1}))
    kb.add_fact(parser.parse_fact("Known(PC01)"))
    kb.add_rule(parser.parse_rule("Missing(?d) => Answer(?d)", "FAILED"))
    kb.add_rule(parser.parse_rule("Known(?d) => Answer(?d)", "SUCCEEDS"))
    events = []
    result = BackwardChainingSolver(kb, trace=events.append).solve(parser.parse_query("Answer(PC01)"))

    assert result["status"] == "PROVED"
    assert result["answers"][0]["used_rules"] == ["SUCCEEDS"]
    backtrack = next(i for i, event in enumerate(events) if event["event"] == "backtrack")
    assert events[backtrack]["rule_id"] == "FAILED"
    assert events[backtrack]["reason"] == "unproved_premises"
    assert events[backtrack + 1]["rule_id"] == "SUCCEEDS"
