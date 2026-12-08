import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from core.knowledge_base import KnowledgeBase
from core.vocabulary import Vocabulary
from inference.backward_chaining import BackwardChainingSolver, solve
from parser.parser import parse_fact, parse_query, parse_rule


@pytest.mark.parametrize(
    "limits, reason",
    [
        ({"max_depth": 1}, "Maximum proof depth"),
        ({"max_steps": 2}, "Maximum inference steps"),
    ],
)
def test_incomplete_search_reports_bound_and_matches_schema(limits, reason):
    kb = KnowledgeBase(Vocabulary({"Answer": 1, "Intermediate": 1, "Seed": 1}))
    kb.add_fact(parse_fact("Answer(Direct)"))
    kb.add_fact(parse_fact("Seed(Derived)"))
    kb.add_rule(parse_rule("Intermediate(?x) => Answer(?x)"))
    kb.add_rule(parse_rule("Seed(?x) => Intermediate(?x)"))
    query = parse_query("Answer(?x)")

    complete = solve(query, kb)
    assert complete["status"] == "PROVED"
    assert {item["substitution"]["?x"] for item in complete["answers"]} == {"Direct", "Derived"}

    limited = solve(query, kb, **limits)
    assert limited["status"] == "TIMEOUT"
    assert limited["answers"] == []
    assert limited["error"]["code"] == "SEARCH_BOUND_REACHED"
    assert reason in limited["error"]["message"]
    schema_file = Path(__file__).resolve().parents[2] / "schemas" / "output.schema.json"
    Draft202012Validator(json.loads(schema_file.read_text(encoding="utf-8"))).validate(limited)


def test_memory_error_is_reported_without_answers(monkeypatch):
    kb = KnowledgeBase(Vocabulary({"Answer": 1}))
    kb.add_fact(parse_fact("Answer(Direct)"))
    solver = BackwardChainingSolver(kb)
    prove_goal = solver._prove_goal

    def fail_after_answer(*args):
        yield from prove_goal(*args)
        raise MemoryError

    monkeypatch.setattr(solver, "_prove_goal", fail_after_answer)
    result = solver.solve(parse_query("Answer(?x)"))
    assert result["status"] == "OUT_OF_MEMORY"
    assert result["answers"] == []
    assert result["error"]["code"] == "OUT_OF_MEMORY"
    schema_file = Path(__file__).resolve().parents[2] / "schemas" / "output.schema.json"
    Draft202012Validator(json.loads(schema_file.read_text(encoding="utf-8"))).validate(result)


# Merged regression coverage
from pathlib import Path
from parser.parser import MiniHornParser
from inference.backward_chaining import BackwardChainingSolver
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]


def test_absent_evidence_returns_unknown_not_false():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb).solve(parser.parse_query("DNSLookupFailed(PC999)"), "TV3-UNKNOWN")
    assert result["status"] == "UNKNOWN"
    assert result["answers"] == []
    assert "error" not in result


def test_step_bound_returns_timeout_not_unknown():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb, max_steps=1).solve(
        parser.parse_query("SuspectGatewayIssue(PC01)"), "TV3-STEP-BOUND"
    )
    assert result["status"] == "TIMEOUT"
    assert result["error"]["code"] == "SEARCH_BOUND_REACHED"
    assert result["answers"] == []


def test_depth_bound_returns_timeout_not_unknown():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb, max_depth=1).solve(
        parser.parse_query("Recommend(PC01, RestartRouter)"), "TV3-DEPTH-BOUND"
    )
    assert result["status"] == "TIMEOUT"
    assert result["error"]["code"] == "SEARCH_BOUND_REACHED"
