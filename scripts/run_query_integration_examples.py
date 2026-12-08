"""Reproduce Phase-4 integration examples and validate the shared result schema."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from jsonschema import validate
from core.vocabulary import Vocabulary
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.rule import Rule
from core.term import Constant, Variable
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService
from inference.forward_chaining import run_forward_chaining

OUT = ROOT / "outputs" / "inference" / "query_integration"
OUT.mkdir(parents=True, exist_ok=True)
SCHEMA = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))


def save_result(result: dict, filename: str) -> None:
    validate(result, SCHEMA)
    (OUT / filename).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    service = QueryService(kb)
    summary = {"suite": "query_integration", "checks": [], "outputs": []}

    default_payload = json.loads((ROOT / "data" / "queries" / "basic_queries.json").read_text(encoding="utf-8"))
    for item in default_payload["queries"]:
        query = parser.parse_query(item["expression"])
        result = service.execute_query(query, item.get("strategy", "backward"), item["id"])
        filename = f"{item['id'].lower().replace('-', '_')}.json"
        save_result(result, filename)
        summary["outputs"].append(filename)
        summary["checks"].append({"query_id": item["id"], "strategy": result["strategy"],
                                  "status": result["status"], "answers": len(result["answers"]), "schema": "PASS"})

    # Variable query through FC and BC should expose the same set of answers.
    q = parser.parse_query("Recommend(PC10, ?action)")
    fc_result = service.execute_query(q, "forward", "Q-FC-VAR")
    save_result(fc_result, "q_fc_variable.json")
    bc_result = service.execute_query(q, "backward", "Q-BC-VAR")
    save_result(bc_result, "q_bc_variable.json")
    fc_answers = {tuple(sorted(a["substitution"].items())) for a in fc_result["answers"]}
    bc_answers = {tuple(sorted(a["substitution"].items())) for a in bc_result["answers"]}
    assert fc_answers == bc_answers and len(fc_answers) == 2
    summary["outputs"].extend(["q_fc_variable.json", "q_bc_variable.json"])
    summary["checks"].append({"case": "FC_BC_PARITY", "status": "PASS", "answers": len(fc_answers)})

    # Add one genuinely new observation and re-run a downstream recommendation.
    update = service.add_fact(parser.parse_fact("DNSLookupFailed(PC06)"))
    assert update["added"] is True
    updated_query = parser.parse_query("Recommend(PC06, CheckDNSSettings)")
    updated_result = service.execute_query(updated_query, "backward", "Q-KB-UPDATE")
    updated_forward = service.execute_query(updated_query, "forward", "Q-KB-UPDATE-FC")
    assert updated_result["status"] == updated_forward["status"] == "PROVED"
    save_result(updated_result, "q_kb_update.json")
    save_result(updated_forward, "q_kb_update_forward.json")
    duplicate = service.add_fact(parser.parse_fact("DNSLookupFailed(PC06)"))
    assert duplicate["added"] is False
    summary["outputs"].extend(["q_kb_update.json", "q_kb_update_forward.json"])
    summary["checks"].append({"case": "KB_UPDATE_AND_DUPLICATE", "status": "PASS",
                              "added_once": update["added"], "duplicate_ignored": not duplicate["added"],
                              "new_revision": update["revision_after"]})

    # A completed but unsuccessful search is UNKNOWN, not FALSE/UNSAT.
    unknown_query = parser.parse_query("SuspectGatewayIssue(PC999)")
    unknown_result = service.execute_query(unknown_query, "backward", "Q-UNKNOWN-COMPLETED")
    save_result(unknown_result, "q_unknown_completed_search.json")
    assert unknown_result["status"] == "UNKNOWN"
    summary["outputs"].append("q_unknown_completed_search.json")
    summary["checks"].append({"case": "UNKNOWN_COMPLETED_SEARCH", "status": "PASS"})

    # Explicit cyclic KB: BC must prune A -> B -> A; FC closure remains finite.
    cycle_vocab = Vocabulary({"A": 1, "B": 1})
    cycle_kb = KnowledgeBase(cycle_vocab)
    cycle_kb.add_rule(Rule([Predicate("B", (Variable("?x"),))], Predicate("A", (Variable("?x"),)), "R-A"))
    cycle_kb.add_rule(Rule([Predicate("A", (Variable("?x"),))], Predicate("B", (Variable("?x"),)), "R-B"))
    from inference.backward_chaining import BackwardChainingSolver
    cycle_result = BackwardChainingSolver(cycle_kb).solve(Predicate("A", (Constant("PC01"),)), "Q-CYCLE")
    save_result(cycle_result, "q_cycle_loop_detected.json")
    assert cycle_result["status"] == "UNKNOWN"
    assert any(e["event"] == "LOOP_DETECTED" for e in cycle_result["trace"])
    summary["outputs"].append("q_cycle_loop_detected.json")
    summary["checks"].append({"case": "BC_LOOP_DETECTION", "status": "PASS",
                              "loop_events": sum(e["event"] == "LOOP_DETECTED" for e in cycle_result["trace"])})

    bound_vocab = Vocabulary({"A": 1, "B": 1, "C": 1})
    bound_kb = KnowledgeBase(bound_vocab)
    bound_kb.add_rule(Rule([Predicate("B", (Variable("?x"),))], Predicate("A", (Variable("?x"),)), "R-AB"))
    bound_kb.add_rule(Rule([Predicate("C", (Variable("?x"),))], Predicate("B", (Variable("?x"),)), "R-BC"))
    bound_kb.add_fact(Predicate("C", (Constant("PC01"),)))
    bound_result = BackwardChainingSolver(bound_kb, max_depth=1, max_steps=100).solve(
        Predicate("A", (Constant("PC01"),)), "Q-BOUND")
    save_result(bound_result, "q_depth_bound_timeout.json")
    assert bound_result["status"] == "TIMEOUT"
    summary["outputs"].append("q_depth_bound_timeout.json")
    summary["checks"].append({"case": "BC_DEPTH_BOUND", "status": "PASS", "status_code": bound_result["status"]})

    # Persist complete forward closure + unique/multiple provenance summary.
    fc = run_forward_chaining(load_knowledge_base(ROOT))
    (OUT / "forward_closure_and_provenance.json").write_text(
        json.dumps(fc.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["outputs"].append("forward_closure_and_provenance.json")
    summary["forward_metrics"] = fc.metrics.to_dict()
    summary["base_facts"] = len(fc.base_facts)
    summary["closure_facts"] = len(fc.facts)
    summary["provenance_conclusions"] = len(fc.provenance)

    summary["all_checks_passed"] = True
    summary["output_schema_validation"] = "PASS"
    (OUT / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
