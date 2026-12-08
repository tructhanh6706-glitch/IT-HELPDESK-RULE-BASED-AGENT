import json
from pathlib import Path
import pytest
from core.knowledge_base import KnowledgeBase
from inference.inference_engine import InferenceEngine
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from explanation.proof_tree import format_predicate

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = json.loads((ROOT / "data/scenarios/all_scenarios.json").read_text(encoding="utf-8"))["scenarios"]


def build_isolated_scenario_kb(scenario):
    full_kb = load_knowledge_base(ROOT)
    kb = KnowledgeBase(full_kb.vocabulary)
    for rule in full_kb.rules:
        kb.add_rule(rule)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    for expression in scenario.get("facts", []):
        kb.add_fact(parser.parse_fact(expression))
    for index, item in enumerate(scenario.get("additional_rules", []), start=1):
        kb.add_rule(parser.parse_rule(item["expression"], item.get("id", f'{scenario["id"]}-AR{index}')))
    return kb, parser


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda item: item["id"])
def test_ticket_scenario_expected_result(scenario):
    kb, parser = build_isolated_scenario_kb(scenario)
    query = parser.parse_query(scenario["query"]["expression"])
    strategy = scenario["query"].get("strategy", "backward")
    actual = InferenceEngine(kb).run(query, strategy, scenario["query"].get("id", scenario["id"]))
    expected = scenario["expected"]
    assert actual["status"] == expected["status"]
    if "substitutions" in expected:
        actual_subs = sorted(
            (tuple(sorted(item["substitution"].items())) for item in actual["answers"])
        )
        expected_subs = sorted(tuple(sorted(item.items())) for item in expected["substitutions"])
        assert actual_subs == expected_subs
    if "answer_count" in expected:
        assert len(actual["answers"]) == expected["answer_count"]
    if "proof_rules" in expected:
        used = set(rule for answer in actual["answers"] for rule in answer["used_rules"])
        assert set(expected["proof_rules"]).issubset(used)
    if scenario["id"] == "SC07":
        target = parser.parse_fact(expected["unique_derived_fact"])
        closure = run_forward_chaining(kb)
        assert closure.facts.count(target) == 1
        actual_sources = {item["rule_id"] for item in closure.provenance_for(target)}
        assert set(expected["possible_proof_rules"]).issubset(actual_sources)
    if scenario["id"] == "SC08":
        used = set(rule for answer in actual["answers"] for rule in answer["used_rules"])
        assert len(used) >= expected["minimum_rule_depth"]
    if scenario["id"] == "SC11":
        assert any(event["event"] == "LOOP_DETECTED" for event in actual["trace"])


def test_scenario_catalog_has_at_least_twelve_and_base_data_has_at_least_fifty_facts():
    payload = json.loads((ROOT / "data/scenarios/all_scenarios.json").read_text(encoding="utf-8"))
    facts = json.loads((ROOT / "data/knowledge_base/facts.json").read_text(encoding="utf-8"))["facts"]
    assert len(payload["scenarios"]) >= 12
    assert len(set(facts)) >= 50


def test_unknown_is_not_false_or_unsat_under_open_world_semantics():
    scenario = next(item for item in SCENARIOS if item["id"] == "SC12")
    kb, parser = build_isolated_scenario_kb(scenario)
    query = parser.parse_query(scenario["query"]["expression"])
    actual = InferenceEngine(kb).run(query, "backward", "SC12-OPEN-WORLD")
    assert actual["status"] == "UNKNOWN"
    assert actual["answers"] == []
    assert actual["status"] not in {"FALSE", "UNSAT"}


def test_suspect_gateway_issue_is_derivable_hypothesis_with_supporting_evidence():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    actual = InferenceEngine(kb).run(parser.parse_query("SuspectGatewayIssue(PC01)"), "backward", "SEM-SUSPECT-01")
    assert actual["status"] == "PROVED"
    answer = actual["answers"][0]
    assert "R01" in answer["used_rules"]
    assert {"NoInternet(PC01)", "WifiAssociated(PC01)", "GatewayUnreachable(PC01)"}.issubset(set(answer["used_facts"]))


# Merged regression coverage
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from core.knowledge_base import KnowledgeBase
from core.vocabulary import Vocabulary
from inference.backward_chaining import BackwardChainingSolver
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]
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
