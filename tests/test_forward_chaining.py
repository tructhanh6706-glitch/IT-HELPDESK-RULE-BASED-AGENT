import json
from pathlib import Path
from jsonschema import validate

from core.vocabulary import Vocabulary
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Constant, Variable
from inference.forward_chaining import run_forward_chaining
from inference.inference_engine import InferenceEngine
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base

ROOT = Path(__file__).resolve().parents[1]


def test_forward_chaining_reaches_fixpoint_and_only_ground_facts():
    kb = load_knowledge_base(ROOT)
    result = run_forward_chaining(kb)
    assert result.metrics.iterations >= 2
    assert result.metrics.derived_facts > 0
    assert len(result.facts) == len(set(result.facts))
    assert all(fact.is_ground for fact in result.facts)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    assert parser.parse_fact("SuspectGatewayIssue(PC01)") in result.facts
    assert parser.parse_fact("Recommend(PC01, RestartRouter)") in result.facts


def test_forward_chaining_retains_multiple_provenance_for_one_fact():
    vocab = Vocabulary({"TriggerA": 1, "TriggerB": 1, "Goal": 1})
    kb = KnowledgeBase(vocab)
    kb.add_fact(Predicate("TriggerA", (Constant("X"),)))
    kb.add_fact(Predicate("TriggerB", (Constant("X"),)))
    kb.add_rule(Rule([Predicate("TriggerA", (Variable("?x"),))],
                     Predicate("Goal", (Variable("?x"),)), "RA"))
    kb.add_rule(Rule([Predicate("TriggerB", (Variable("?x"),))],
                     Predicate("Goal", (Variable("?x"),)), "RB"))
    result = run_forward_chaining(kb)
    conclusion = Predicate("Goal", (Constant("X"),))
    assert result.facts.count(conclusion) == 1
    assert {entry["rule_id"] for entry in result.provenance_for(conclusion)} == {"RA", "RB"}


def test_forward_chaining_terminates_on_cycle():
    vocab = Vocabulary({"A": 1, "B": 1})
    kb = KnowledgeBase(vocab)
    kb.add_fact(Predicate("A", (Constant("X"),)))
    kb.add_rule(Rule([Predicate("A", (Variable("?x"),))],
                     Predicate("B", (Variable("?x"),)), "R1"))
    kb.add_rule(Rule([Predicate("B", (Variable("?x"),))],
                     Predicate("A", (Variable("?x"),)), "R2"))
    result = run_forward_chaining(kb)
    assert len(result.facts) == 2
    assert result.metrics.iterations <= 3


def test_forward_and_backward_share_query_result_schema():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    query = parser.parse_query("Recommend(PC10, ?action)")
    engine = InferenceEngine(kb)
    forward = engine.run(query, "forward", "Q-FC")
    backward = engine.run(query, "backward", "Q-BC")
    schema = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    validate(forward, schema)
    validate(backward, schema)
    assert forward["status"] == backward["status"] == "PROVED"
    assert {a["substitution"]["?action"] for a in forward["answers"]} == {
        a["substitution"]["?action"] for a in backward["answers"]
    }


def test_forward_provenance_keeps_two_paths_for_pc07_flag():
    kb = load_knowledge_base(ROOT)
    result = run_forward_chaining(kb)
    fact = Predicate("Flag", (Constant("T7"), Constant("NetworkTeam")))
    assert len(result.provenance_for(fact)) >= 2
