"""Re-run all backward-strategy queries from the Phase-2 query fixtures."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jsonschema import Draft202012Validator
from services.kb_loader import load_knowledge_base
from parser.parser import MiniHornParser
from inference.backward_chaining import BackwardChainingSolver


def main() -> int:
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--trace", action="store_true", help="Save search events as separate JSON files.")
    options = arguments.parse_args()
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    events = []
    solver = BackwardChainingSolver(kb, trace=events.append if options.trace else None)
    schema = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    summary = []

    query_items = []
    for source_name in ("basic_queries.json", "variable_queries.json"):
        source_path = ROOT / "data" / "queries" / source_name
        source = json.loads(source_path.read_text(encoding="utf-8"))
        query_items.extend(item for item in source.get("queries", []) if item.get("strategy") == "backward")
    # Extra fixture demonstrates that a completed unsuccessful search is UNKNOWN,
    # rather than a closed-world FALSE conclusion.
    query_items.append({"id": "Q-UNKNOWN-01", "expression": "SuspectGatewayIssue(PC999)", "strategy": "backward"})

    for item in query_items:
        events.clear()
        query = parser.parse_query(item["expression"])
        result = solver.solve(query, item["id"])
        errors = list(validator.iter_errors(result))
        if errors:
            raise RuntimeError(f"{item['id']} output schema errors: {[err.message for err in errors]}")
        output_name = item["id"].lower().replace("-", "_") + ".json"
        output_path = ROOT / "outputs" / "phase3" / output_name
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if options.trace:
            trace_path = output_path.with_suffix(".trace.json")
            trace_path.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        summary.append({
            "query_id": item["id"],
            "query": item["expression"],
            "status": result["status"],
            "answer_count": len(result["answers"]),
            "substitutions": [answer["substitution"] for answer in result["answers"]],
            "schema_valid": True,
            "output_file": f"outputs/phase3/{output_name}",
        })

    summary_path = ROOT / "outputs" / "phase3" / "run_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "predicate_count": len(kb.vocabulary),
        "ground_fact_count": len(kb.facts),
        "rule_count": len(kb.rules),
        "backward_queries_run": len(summary),
        "schema_valid": all(item["schema_valid"] for item in summary),
        "summary_file": str(summary_path.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
