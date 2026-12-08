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
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]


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


# Merged regression coverage
from pathlib import Path
from core.vocabulary import Vocabulary
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Constant, Variable
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]


def make_atom(name, *args):
    return Predicate(name, tuple(Constant(value) if isinstance(value, str) else value for value in args))


def test_fc_one_step_derives_exact_head():
    kb = KnowledgeBase(Vocabulary({"Input": 1, "Output": 1}))
    kb.add_fact(make_atom("Input", "A"))
    kb.add_rule(Rule([make_atom("Input", Variable("?x"))],
                     make_atom("Output", Variable("?x")), "R1"))
    result = run_forward_chaining(kb)
    assert make_atom("Output", "A") in result.facts
    assert result.metrics.derived_facts == 1


def test_fc_multilevel_rule_chain_reaches_fixpoint():
    kb = KnowledgeBase(Vocabulary({"Input": 1, "Middle": 1, "Output": 1}))
    kb.add_fact(make_atom("Input", "A"))
    kb.add_rule(Rule([make_atom("Input", Variable("?x"))],
                     make_atom("Middle", Variable("?x")), "R1"))
    kb.add_rule(Rule([make_atom("Middle", Variable("?x"))],
                     make_atom("Output", Variable("?x")), "R2"))
    result = run_forward_chaining(kb)
    assert make_atom("Output", "A") in result.facts
    assert result.metrics.derived_facts == 2
    assert result.metrics.iterations >= 3
    assert len(result.facts) == len(set(result.facts))


def test_fc_fact_duplicate_and_two_derivations_are_handled_separately():
    kb = KnowledgeBase(Vocabulary({"TriggerA": 1, "TriggerB": 1, "Goal": 1}))
    a, b = make_atom("TriggerA", "X"), make_atom("TriggerB", "X")
    assert kb.add_fact(a) is True
    assert kb.add_fact(a) is False
    kb.add_fact(b)
    for rid, source in [("RA", "TriggerA"), ("RB", "TriggerB")]:
        kb.add_rule(Rule([make_atom(source, Variable("?x"))],
                         make_atom("Goal", Variable("?x")), rid))
    result = run_forward_chaining(kb)
    conclusion = make_atom("Goal", "X")
    assert result.facts.count(conclusion) == 1
    assert {row["rule_id"] for row in result.provenance_for(conclusion)} == {"RA", "RB"}


def test_fc_finite_cycle_terminates_without_adding_duplicate_facts():
    kb = KnowledgeBase(Vocabulary({"A": 1, "B": 1}))
    kb.add_fact(make_atom("A", "X"))
    kb.add_rule(Rule([make_atom("A", Variable("?x"))], make_atom("B", Variable("?x")), "R1"))
    kb.add_rule(Rule([make_atom("B", Variable("?x"))], make_atom("A", Variable("?x")), "R2"))
    result = run_forward_chaining(kb)
    assert set(result.facts) == {make_atom("A", "X"), make_atom("B", "X")}
    assert len(result.facts) == 2
    assert result.metrics.iterations <= 3


def test_fc_standard_queries_are_present_in_closure():
    kb = load_knowledge_base(ROOT)
    result = run_forward_chaining(kb)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    expected = [
        "SuspectGatewayIssue(PC01)",
        "Recommend(PC01, RestartRouter)",
        "Flag(T1, NetworkTeam)",
    ]
    for expression in expected:
        assert parser.parse_query(expression) in result.facts


def test_fc_closure_is_ground_and_unique_for_entire_knowledge_base():
    kb = load_knowledge_base(ROOT)
    result = run_forward_chaining(kb)
    assert len(result.facts) == len(set(result.facts))
    assert all(fact.is_ground for fact in result.facts)
    assert len(result.facts) >= len(kb.facts)
    assert result.metrics.derived_facts == len(result.facts) - len(kb.facts)
