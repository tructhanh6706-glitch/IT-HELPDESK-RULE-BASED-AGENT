"""TV2 parser, unification/substitution, and forward-chaining checks."""
from pathlib import Path
import unittest
import json

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.substitution import Substitution
from inference.standardize_apart import standardize_apart
from core.term import Constant, Variable
from core.unification import unify
from core.vocabulary import Vocabulary
from inference.forward_chaining import run_forward_chaining
from parser.lexer import ParseError, tokenize
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from evaluation.result_comparator import build_comparison


ROOT = Path(__file__).resolve().parents[2]


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.parser = MiniHornParser({"Connected": 1, "Ticket": 2, "Flag": 2})

    def test_tokenizer_tracks_positions_and_operators(self):
        tokens = tokenize('Connected(?device) & Ticket(T1, "DNS host") => Flag(T1, NetworkTeam)')
        self.assertEqual(tokens[-1].kind, "EOF")
        self.assertEqual([t.kind for t in tokens if t.kind in {"AND", "IMPLIES"}], ["AND", "IMPLIES"])
        self.assertEqual(tokens[0].position, 0)

    def test_parse_fact_and_escaped_string_constant(self):
        fact = self.parser.parse_fact('Ticket(T1, "DNS \\\"primary\\\"")')
        self.assertEqual(fact.args, (Constant("T1"), Constant('DNS "primary"')))

    def test_parse_query_and_multi_premise_rule(self):
        query = self.parser.parse_query("Flag(?ticket, NetworkTeam)")
        rule = self.parser.parse_rule("Connected(?device) & Ticket(?ticket, ?device) => Flag(?ticket, NetworkTeam)")
        self.assertIsInstance(query.args[0], Variable)
        self.assertEqual(len(rule.body), 2)
        self.assertEqual(rule.head.name, "Flag")

    def test_all_shared_scenario_facts_queries_and_extra_rules_parse(self):
        vocabulary = Vocabulary.from_json(ROOT / "data/knowledge_base/predicates.json")
        parser = MiniHornParser(vocabulary.as_dict())
        payload = json.loads((ROOT / "data/scenarios/all_scenarios.json").read_text(encoding="utf-8"))
        for scenario in payload["scenarios"]:
            with self.subTest(scenario=scenario["id"]):
                for fact in scenario["facts"]:
                    parser.parse_fact(fact)
                parser.parse_query(scenario["query"]["expression"])
                for item in scenario.get("additional_rules", []):
                    parser.parse_rule(item["expression"], item.get("id"))

    def test_invalid_inputs_are_rejected(self):
        cases = [
            (self.parser.parse_fact, "Connected(?device)", "INVALID_FACT"),
            (self.parser.parse_fact, 'Connected("")', "INVALID_TERM"),
            (self.parser.parse_fact, "Connected(PC01", "MISSING_DELIMITER"),
            (self.parser.parse_query, "Unknown(PC01)", "UNKNOWN_PREDICATE"),
            (self.parser.parse_query, "Ticket(PC01)", "ARITY_MISMATCH"),
            (self.parser.parse_rule, "Connected(PC01) => Flag(?x, NetworkTeam)", "UNSAFE_RULE"),
            (self.parser.parse_rule, "Connected(PC01) => Flag(PC01, NetworkTeam) & Connected(PC01)", "UNEXPECTED_TOKEN"),
        ]
        for parse, source, code in cases:
            with self.subTest(source=source), self.assertRaises(ParseError) as error:
                parse(source)
            self.assertEqual(error.exception.code, code)


class UnificationTests(unittest.TestCase):
    def test_unify_terms_and_predicates(self):
        theta = unify(Predicate("Ticket", (Variable("?t"), Variable("?d"))),
                      Predicate("Ticket", (Constant("T1"), Constant("PC01"))))
        self.assertIsNotNone(theta)
        self.assertEqual(theta.to_strings(), {"?d": "PC01", "?t": "T1"})
        self.assertIsNone(unify(Predicate("Ticket", (Constant("T1"),)),
                                Predicate("Connected", (Constant("T1"),))))
        self.assertIsNone(unify(Constant("PC01"), Constant("PC02")))

    def test_variable_aliases_resolve_and_substitutions_compose(self):
        first = unify(Variable("?x"), Variable("?y"))
        second = unify(first.apply(Variable("?y")), Constant("PC01"))
        merged = first.compose(second)
        self.assertEqual(merged.apply(Variable("?x")), Constant("PC01"))
        self.assertEqual(merged.apply(Variable("?y")), Constant("PC01"))

    def test_mgu_handles_multiple_variables_and_rejects_arity_conflicts(self):
        left = Predicate("Pair", (Variable("?x"), Variable("?y")))
        right = Predicate("Pair", (Variable("?y"), Constant("PC01")))
        theta = unify(left, right)
        self.assertEqual(theta.apply(left), theta.apply(right))
        self.assertIsNone(unify(Predicate("Pair", (Constant("A"),)),
                                Predicate("Pair", (Constant("A"), Constant("B")))))

    def test_substitution_applies_to_a_rule(self):
        rule = Rule([Predicate("Connected", (Variable("?x"),))],
                    Predicate("Flag", (Variable("?x"), Variable("?team"))))
        applied = Substitution({"?x": Constant("PC01"), "?team": Constant("NetworkTeam")}).apply(rule)
        self.assertEqual(applied.head, Predicate("Flag", (Constant("PC01"), Constant("NetworkTeam"))))

    def test_standardize_apart_uses_fresh_names_and_respects_reserved_names(self):
        rule = Rule([Predicate("Connected", (Variable("?x"),))], Predicate("Flag", (Variable("?x"),)))
        first, first_map = standardize_apart(rule, 1, {"?__p06_1_0_x"})
        second, _ = standardize_apart(rule, 2)
        self.assertNotEqual(first.head.args[0], second.head.args[0])
        self.assertNotIn(first_map["?x"].name, {"?x", "?__p06_1_0_x"})


class ForwardChainingTests(unittest.TestCase):
    def test_standard_queries_match_backward_chaining_baseline(self):
        report = build_comparison()
        self.assertEqual(report["query_count"], 6)
        self.assertTrue(report["all_match"])

    def test_project_knowledge_base_reaches_fixpoint_with_provenance(self):
        kb = load_knowledge_base(ROOT)
        result = run_forward_chaining(kb)
        query = MiniHornParser().parse_query("Recommend(PC01, RestartRouter)")
        self.assertTrue(result.proves(query))
        self.assertEqual(len(result.facts), len(set(result.facts)))
        self.assertGreater(result.metrics.derived_facts, 0)
        self.assertTrue(all(result.provenance[f] for f in result.facts if f not in kb.facts))

    def test_duplicate_conclusion_keeps_distinct_proof_paths(self):
        vocabulary = Vocabulary({"ObservedA": 1, "ObservedB": 1, "Conclusion": 1})
        kb = KnowledgeBase(vocabulary)
        pc = Constant("PC01")
        kb.add_fact(Predicate("ObservedA", (pc,)))
        kb.add_fact(Predicate("ObservedB", (pc,)))
        kb.add_rule(Rule([Predicate("ObservedA", (Variable("?x"),))],
                         Predicate("Conclusion", (Variable("?x"),)), "R1"))
        kb.add_rule(Rule([Predicate("ObservedB", (Variable("?x"),))],
                         Predicate("Conclusion", (Variable("?x"),)), "R2"))
        result = run_forward_chaining(kb)
        conclusion = Predicate("Conclusion", (pc,))
        self.assertEqual(result.facts.count(conclusion), 1)
        self.assertEqual({p.rule_id for p in result.provenance[conclusion]}, {"R1", "R2"})

    def test_cycle_terminates_at_fixpoint(self):
        vocabulary = Vocabulary({"A": 1, "B": 1})
        kb = KnowledgeBase(vocabulary)
        item = Constant("X")
        kb.add_fact(Predicate("A", (item,)))
        kb.add_rule(Rule([Predicate("A", (Variable("?x"),))], Predicate("B", (Variable("?x"),))))
        kb.add_rule(Rule([Predicate("B", (Variable("?x"),))], Predicate("A", (Variable("?x"),))))
        result = run_forward_chaining(kb)
        self.assertEqual(set(result.facts), {Predicate("A", (item,)), Predicate("B", (item,))})


if __name__ == "__main__":
    unittest.main()
