import json
from pathlib import Path
from jsonschema import validate

from core.vocabulary import Vocabulary
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Constant, Variable
from inference.standardize_apart import standardize_apart
from inference.backward_chaining import BackwardChainingSolver
from inference.inference_engine import InferenceEngine
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService

ROOT = Path(__file__).resolve().parents[2]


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


# Merged regression coverage
import json
import subprocess
import sys
from pathlib import Path
from jsonschema import Draft202012Validator
from parser.parser import MiniHornParser
from inference.inference_engine import InferenceEngine
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas/output.schema.json").read_text(encoding="utf-8"))


def test_both_strategies_return_schema_valid_equivalent_answers():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    query = parser.parse_query("Recommend(PC10, ?action)")
    forward = InferenceEngine(kb).run(query, "forward", "INT-FC")
    backward = InferenceEngine(kb).run(query, "backward", "INT-BC")
    validator = Draft202012Validator(SCHEMA)
    assert not list(validator.iter_errors(forward))
    assert not list(validator.iter_errors(backward))
    assert forward["status"] == backward["status"] == "PROVED"
    assert {x["substitution"]["?action"] for x in forward["answers"]} == {
        x["substitution"]["?action"] for x in backward["answers"]
    }


def test_status_contract_does_not_expose_false_or_unsat_as_absence_inference():
    statuses = SCHEMA["properties"]["status"]["enum"]
    assert "UNKNOWN" in statuses
    assert "FALSE" not in statuses
    assert "UNSAT" not in statuses


def test_cli_default_mode_writes_valid_query_results(tmp_path):
    output = tmp_path / "cli_query.json"
    process = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "--output", str(output), "--pretty"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    payload = json.loads(output.read_text(encoding="utf-8"))
    results = payload["results"] if isinstance(payload, dict) and "results" in payload else [payload]
    validator = Draft202012Validator(SCHEMA)
    assert results
    for result in results:
        assert not list(validator.iter_errors(result))


def test_backward_metrics_include_benchmark_counters():
    from inference.backward_chaining import BackwardChainingSolver
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb).solve(
        parser.parse_query("Recommend(PC10, ?action)"), "METRICS-BC"
    )
    metrics = result["execution"]["metrics"]
    assert metrics["attempted_unifications"] > 0
    assert metrics["rule_activations"] > 0
    assert metrics["derived_facts"] == 0


# Merged regression coverage
"""Acceptance tests for the Phase-6 reproducible handoff evidence."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(name: str):
    return json.loads((ROOT / "outputs" / "inference" / name).read_text(encoding="utf-8"))


def test_demo_summary_all_checks_pass():
    summary = _read("demo_summary.json")
    assert summary["overall_status"] == "PASS"
    assert all(summary["checks"].values())


def test_three_layer_and_loop_demo_are_reproducible():
    proof = _read("demo_sc08_three_layer_proof.json")
    cycle = _read("demo_cycle_detection.json")
    assert proof["status"] == "PROVED"
    assert proof["answers"][0]["used_rules"] == ["R01", "R02", "R03"]
    assert cycle["status"] == "UNKNOWN"
    assert cycle["execution"]["metrics"]["loop_pruned"] >= 1
