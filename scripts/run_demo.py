"""Reproducible demonstration of the helpdesk reasoning pipeline.

Run from the project root:
    python scripts/run_demo.py

The script saves JSON evidence under outputs/inference/ and prints a concise
presentation transcript. It uses the exact project vocabulary and rule files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from core.knowledge_base import KnowledgeBase
from core.term import Constant, Variable
from core.unification import unify
from core.vocabulary import Vocabulary
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def isolated_scenario_kb(vocabulary, parser, scenario: dict) -> KnowledgeBase:
    """Build a ticket-isolated KB with the common production rules."""
    kb = KnowledgeBase(vocabulary)
    rules_payload = read_json(PROJECT_ROOT / "data/knowledge_base/rules.json")
    for item in rules_payload.get("rules", []):
        kb.add_rule(parser.parse_rule(item["expression"], item.get("id"), item.get("category")))
    for expression in scenario.get("facts", []):
        kb.add_fact(parser.parse_fact(expression))
    for item in scenario.get("additional_rules", []):
        kb.add_rule(parser.parse_rule(item["expression"], item.get("id"), item.get("category")))
    return kb


def main() -> int:
    output_dir = PROJECT_ROOT / "outputs/inference"
    output_dir.mkdir(parents=True, exist_ok=True)

    vocabulary = Vocabulary.from_json(PROJECT_ROOT / "data/knowledge_base/predicates.json")
    parser = MiniHornParser(vocabulary.as_dict())
    base_kb = load_knowledge_base(PROJECT_ROOT)

    # 1) Parser and grammar demonstration.
    parsed_rule = parser.parse_rule(
        "NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d) => SuspectGatewayIssue(?d)"
    )
    parse_result = {
        "input": "NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d) => SuspectGatewayIssue(?d)",
        "body_predicates": [p.name for p in parsed_rule.body],
        "head_predicate": parsed_rule.head.name,
        "body_arity": [p.arity for p in parsed_rule.body],
        "head_arity": parsed_rule.head.arity,
        "status": "PASS",
    }
    dump_json(output_dir / "demo_parser.json", parse_result)

    # 2) Most-general unifier.
    theta = unify(Variable("?device"), Constant("PC01"))
    unify_result = {
        "left": "?device",
        "right": "PC01",
        "mgu": {key: value.value for key, value in (theta.mapping if theta else {}).items()},
        "unification_succeeded": theta is not None,
        "status": "PASS" if theta else "FAIL",
    }
    dump_json(output_dir / "demo_unification.json", unify_result)

    # 3) Forward chaining fixpoint.
    fc = run_forward_chaining(base_kb)
    fc_result = {
        "base_facts": len(base_kb.facts),
        "rules": len(base_kb.rules),
        "predicates": len(vocabulary),
        "closure_facts": len(fc.facts),
        "derived_facts": fc.metrics.derived_facts,
        "metrics": fc.metrics.to_dict(),
        "status": "PASS" if len(fc.facts) == 104 else "REVIEW",
    }
    dump_json(output_dir / "demo_forward_chaining.json", fc_result)

    # 4) Three-layer Backward Chaining proof (SC08).
    scenario_payload = read_json(PROJECT_ROOT / "data/scenarios/all_scenarios.json")
    scenarios = {item["id"]: item for item in scenario_payload["scenarios"]}
    sc08 = scenarios["SC08"]
    kb08 = isolated_scenario_kb(vocabulary, parser, sc08)
    q08 = parser.parse_query(sc08["query"]["expression"])
    r08 = QueryService(kb08).execute_query(q08, "backward", sc08["query"]["id"])
    dump_json(output_dir / "demo_sc08_three_layer_proof.json", r08)
    proof_rules = r08["answers"][0]["used_rules"] if r08["answers"] else []

    # 5) Variable query returning multiple distinct recommendations.
    qvar = parser.parse_query("Recommend(PC10, ?action)")
    rvar = QueryService(base_kb).execute_query(qvar, "backward", "DEMO-VARIABLE")
    dump_json(output_dir / "demo_variable_query.json", rvar)

    # 6) UNKNOWN without Closed World Assumption.
    qunk = parser.parse_query("DNSLookupFailed(PC99)")
    runk = QueryService(base_kb).execute_query(qunk, "backward", "DEMO-UNKNOWN")
    dump_json(output_dir / "demo_unknown.json", runk)

    # 7) Loop detection on test-only cycle scenario (SC11).
    sc11 = scenarios["SC11"]
    kb11 = isolated_scenario_kb(vocabulary, parser, sc11)
    q11 = parser.parse_query(sc11["query"]["expression"])
    r11 = QueryService(kb11).execute_query(q11, "backward", sc11["query"]["id"])
    dump_json(output_dir / "demo_cycle_detection.json", r11)

    # 8) Single manifest to make results easy to audit.
    summary = {
        "project": "P06 - IT Helpdesk Rule-Based Agent",
        "reproducible_demo": True,
        "checks": {
            "parser": parse_result["status"] == "PASS",
            "mgu": unify_result["status"] == "PASS",
            "forward_chaining_fixpoint": fc_result["status"] == "PASS",
            "three_layer_backward_proof": r08["status"] == "PROVED" and proof_rules == ["R01", "R02", "R03"],
            "variable_query_two_answers": rvar["status"] == "PROVED" and len(rvar["answers"]) == 2,
            "unknown_without_cwa": runk["status"] == "UNKNOWN",
            "cycle_pruned": r11["status"] == "UNKNOWN" and r11["execution"]["metrics"]["loop_pruned"] >= 1,
        },
        "sc08": {"query": sc08["query"]["expression"], "status": r08["status"], "proof_rules": proof_rules,
                 "used_facts": r08["answers"][0]["used_facts"] if r08["answers"] else []},
        "variable_query": {"query": "Recommend(PC10, ?action)", "status": rvar["status"],
                            "answers": [a["substitution"] for a in rvar["answers"]]},
        "unknown": {"query": "DNSLookupFailed(PC99)", "status": runk["status"]},
        "cycle": {"query": sc11["query"]["expression"], "status": r11["status"],
                  "loop_pruned": r11["execution"]["metrics"]["loop_pruned"],
                  "loop_events": [e for e in r11["trace"] if e["event"] == "LOOP_DETECTED"]},
        "forward_chaining": fc_result,
        "outputs": [
            "demo_parser.json", "demo_unification.json", "demo_forward_chaining.json",
            "demo_sc08_three_layer_proof.json", "demo_variable_query.json",
            "demo_unknown.json", "demo_cycle_detection.json",
        ],
    }
    all_pass = all(value is True for value in summary["checks"].values())
    summary["overall_status"] = "PASS" if all_pass else "REVIEW_REQUIRED"
    dump_json(output_dir / "demo_summary.json", summary)

    print("=" * 72)
    print("P06 - IT HELPDESK RULE-BASED AGENT | FINAL DEMO")
    print("=" * 72)
    print(f"Vocabulary: {len(vocabulary)} predicates | {len(base_kb.rules)} Horn rules | {len(base_kb.facts)} base facts")
    print(f"Parser: {parse_result['status']} | MGU: {unify_result['mgu']}")
    print(f"Forward Chaining: {len(fc.facts)} facts in closure ({fc.metrics.derived_facts} new), {fc.metrics.iterations} iterations")
    print(f"SC08 3-layer query: {r08['status']} | rules: {' -> '.join(proof_rules)}")
    print(f"Variable query: {rvar['status']} | answers: {[a['substitution'] for a in rvar['answers']]}")
    print(f"UNKNOWN case: {runk['status']} | cycle case: {r11['status']} | loop pruned: {r11['execution']['metrics']['loop_pruned']}")
    print(f"Overall demo: {summary['overall_status']}")
    print(f"Evidence: {output_dir.relative_to(PROJECT_ROOT)}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
