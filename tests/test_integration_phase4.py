import json
from pathlib import Path
from jsonschema import validate

from core.vocabulary import Vocabulary
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Constant, Variable
from core.standardize import standardize_apart
from inference.backward_chaining import BackwardChainingSolver
from inference.inference_engine import InferenceEngine
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base
from services.query_service import QueryService

ROOT = Path(__file__).resolve().parents[1]


def test_standardize_apart_creates_fresh_variables_for_each_application():
    rule = Rule([Predicate("Parent", (Variable("?x"), Variable("?y")))],
                Predicate("Ancestor", (Variable("?x"), Variable("?y"))), "R1")
    first, _ = standardize_apart(rule, 1, {"?x", "?y"})
    second, _ = standardize_apart(rule, 2, {"?x", "?y"})
    first_names = {arg.name for atom in [*first.body, first.head] for arg in atom.args if isinstance(arg, Variable)}
    second_names = {arg.name for atom in [*second.body, second.head] for arg in atom.args if isinstance(arg, Variable)}
    assert first_names.isdisjoint(second_names)
    assert "?x" not in first_names and "?y" not in second_names


def test_backward_chaining_prunes_a_to_b_to_a_cycle_as_unknown():
    vocab = Vocabulary({"A": 1, "B": 1})
    kb = KnowledgeBase(vocab)
    kb.add_rule(Rule([Predicate("B", (Variable("?x"),))], Predicate("A", (Variable("?x"),)), "RA"))
    kb.add_rule(Rule([Predicate("A", (Variable("?x"),))], Predicate("B", (Variable("?x"),)), "RB"))
    result = BackwardChainingSolver(kb).solve(Predicate("A", (Constant("PC01"),)), "Q-CYCLE")
    assert result["status"] == "UNKNOWN"
    assert any(event["event"] == "LOOP_DETECTED" for event in result["trace"])
    assert any(event["event"] == "RULE_BRANCH" and event["outcome"] == "FAILED" for event in result["trace"])


def test_backward_chaining_reports_timeout_when_bound_is_hit():
    vocab = Vocabulary({"A": 1, "B": 1, "C": 1})
    kb = KnowledgeBase(vocab)
    kb.add_rule(Rule([Predicate("B", (Variable("?x"),))], Predicate("A", (Variable("?x"),)), "RA"))
    kb.add_rule(Rule([Predicate("C", (Variable("?x"),))], Predicate("B", (Variable("?x"),)), "RB"))
    kb.add_fact(Predicate("C", (Constant("PC01"),)))
    result = BackwardChainingSolver(kb, max_depth=1, max_steps=100).solve(
        Predicate("A", (Constant("PC01"),)), "Q-BOUND")
    assert result["status"] == "TIMEOUT"
    assert result["error"]["code"] == "SEARCH_BOUND_REACHED"


def test_kb_update_adds_only_new_ground_fact_and_changes_query_result():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    service = QueryService(kb)
    update = service.add_fact(parser.parse_fact("DNSLookupFailed(PC06)"))
    assert update["added"] is True
    assert update["revision_after"] == update["revision_before"] + 1
    duplicate = service.add_fact(parser.parse_fact("DNSLookupFailed(PC06)"))
    assert duplicate["added"] is False
    assert duplicate["revision_after"] == duplicate["revision_before"]
    query = parser.parse_query("Recommend(PC06, CheckDNSSettings)")
    result = service.execute_query(query, "backward", "Q-UPDATE")
    forward_result = service.execute_query(query, "forward", "Q-UPDATE-FC")
    assert result["status"] == forward_result["status"] == "PROVED"
    assert "R05" in result["answers"][0]["used_rules"]
    assert result["answers"][0]["substitution"] == forward_result["answers"][0]["substitution"]


def test_cli_facade_results_validate_against_shared_schema():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    engine = InferenceEngine(kb)
    schema = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    for strategy in ["forward", "backward"]:
        result = engine.run(parser.parse_query("Flag(T1, NetworkTeam)"), strategy, f"Q-{strategy}")
        validate(result, schema)
        assert result["status"] == "PROVED"
