"""Run scenario validation and compare FC and BC performance."""
from __future__ import annotations

import csv
import gc
import json
import platform
import statistics
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from jsonschema import Draft202012Validator

from core.knowledge_base import KnowledgeBase
from inference.forward_chaining import run_forward_chaining
from inference.inference_engine import InferenceEngine
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.benchmark_service import load_benchmark_definition
from explanation.proof_tree import format_predicate
from evaluation.performance_tracker import summarize_samples

OUTPUT = ROOT / "outputs" / "test_results"
CONFIG, QUERY_ITEMS = load_benchmark_definition(ROOT)
REPETITIONS = int(CONFIG["repetitions_per_strategy_query"])
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_scenario_kb(scenario: dict):
    """Use project rules but only the facts belonging to this ticket fixture."""
    full = load_knowledge_base(ROOT)
    kb = KnowledgeBase(full.vocabulary)
    for rule in full.rules:
        kb.add_rule(rule)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    for expression in scenario.get("facts", []):
        kb.add_fact(parser.parse_fact(expression))
    for index, item in enumerate(scenario.get("additional_rules", []), start=1):
        rule_id = item.get("id", f'{scenario["id"]}-AR{index}')
        kb.add_rule(parser.parse_rule(item["expression"], rule_id))
    return kb, parser


def answer_signature(result: dict) -> list[tuple[tuple[str, str], ...]]:
    return sorted(tuple(sorted(answer.get("substitution", {}).items())) for answer in result.get("answers", []))


def run_ticket_scenarios() -> dict:
    catalog_path = ROOT / "data" / "scenarios" / "all_scenarios.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    summary_items = []
    for scenario in catalog["scenarios"]:
        kb, parser = load_scenario_kb(scenario)
        query = parser.parse_query(scenario["query"]["expression"])
        strategy = scenario["query"].get("strategy", "backward")
        query_id = scenario["query"].get("id", scenario["id"])
        result = InferenceEngine(kb).run(query, strategy, query_id)
        validation_errors = list(validator.iter_errors(result))
        if validation_errors:
            raise AssertionError(f'{scenario["id"]}: schema errors: {[e.message for e in validation_errors]}')

        expected = scenario["expected"]
        assert result["status"] == expected["status"], (scenario["id"], result["status"], expected["status"])
        if "substitutions" in expected:
            actual_subs = answer_signature(result)
            expected_subs = sorted(tuple(sorted(item.items())) for item in expected["substitutions"])
            assert actual_subs == expected_subs, (scenario["id"], actual_subs, expected_subs)
        if "answer_count" in expected:
            assert len(result["answers"]) == expected["answer_count"], scenario["id"]
        if "proof_rules" in expected:
            used = {rule for answer in result["answers"] for rule in answer["used_rules"]}
            assert set(expected["proof_rules"]).issubset(used), (scenario["id"], used)

        scenario_extra = {}
        if scenario["id"] == "SC07":
            target = parser.parse_fact(expected["unique_derived_fact"])
            closure = run_forward_chaining(kb)
            derivations = closure.provenance_for(target)
            rules = sorted({entry["rule_id"] for entry in derivations})
            assert closure.facts.count(target) == 1
            assert set(expected["possible_proof_rules"]).issubset(rules)
            scenario_extra = {"unique_fact_count": 1, "provenance_rules": rules}
        elif scenario["id"] == "SC08":
            used = sorted({rule for answer in result["answers"] for rule in answer["used_rules"]})
            assert len(used) >= expected["minimum_rule_depth"]
            scenario_extra = {"rule_chain": used, "rule_depth_at_least": expected["minimum_rule_depth"]}
        elif scenario["id"] == "SC11":
            events = [event["event"] for event in result.get("trace", [])]
            assert "LOOP_DETECTED" in events
            scenario_extra = {"loop_detected": True, "trace_events": sorted(set(events))}
        elif scenario["id"] == "SC12":
            assert result["answers"] == [] and result["status"] == "UNKNOWN"
            scenario_extra = {"open_world_semantics": True, "false_not_inferred": True}

        output_path = OUTPUT / "scenarios" / f'{scenario["id"]}.json'
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        summary_items.append({
            "scenario_id": scenario["id"],
            "title": scenario["title"],
            "query": scenario["query"]["expression"],
            "strategy": strategy,
            "expected_status": expected["status"],
            "actual_status": result["status"],
            "answer_count": len(result["answers"]),
            "substitutions": [a["substitution"] for a in result["answers"]],
            "schema_validation": "PASS",
            "scenario_assertions": scenario_extra,
            "output": str(output_path.relative_to(ROOT)).replace("\\", "/"),
            "status": "PASS",
        })

    facts = json.loads((ROOT / "data" / "knowledge_base" / "facts.json").read_text(encoding="utf-8"))["facts"]
    assert len(set(facts)) >= 50
    report = {
        "suite": "scenario_and_inference_validation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenario_count": len(summary_items),
        "scenario_catalog_ground_facts": len(set(facts)),
        "passed": sum(item["status"] == "PASS" for item in summary_items),
        "failed": sum(item["status"] != "PASS" for item in summary_items),
        "semantics": {
            "PROVED": "The positive Horn query is derivable from the provided facts/rules; not proof of physical root cause.",
            "UNKNOWN": "No proof was found from the current KB; absence is not inferred as FALSE/UNSAT.",
            "TIMEOUT": "The configured search depth/step bound was reached.",
        },
        "scenarios": summary_items,
    }
    (OUTPUT / "ticket_scenario_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUTPUT / "ticket_scenario_results.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=["scenario_id", "title", "query", "strategy", "expected_status", "actual_status", "answer_count", "schema_validation", "status", "output"])
        writer.writeheader()
        for row in summary_items:
            writer.writerow({key: row.get(key) for key in writer.fieldnames})
    return report


def run_benchmark() -> dict:
    schema = json.loads((ROOT / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    queries = [(item["id"], item["expression"]) for item in QUERY_ITEMS]
    rows = []
    parity_rows = []
    for query_id, expression in queries:
        query = parser.parse_query(expression)
        strategy_results = {}
        for strategy in ["forward", "backward"]:
            latencies: list[float] = []
            memory_peaks: list[int] = []
            metric_samples: list[dict] = []
            last_result = None
            for run_index in range(REPETITIONS):
                gc.collect()
                tracemalloc.start()
                tracemalloc.reset_peak()
                started = time.perf_counter()
                last_result = InferenceEngine(kb).run(query, strategy, f"{query_id}-{strategy.upper()}-{run_index + 1}")
                elapsed_ms = (time.perf_counter() - started) * 1000.0
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                schema_errors = list(validator.iter_errors(last_result))
                if schema_errors:
                    raise AssertionError(f"{query_id}/{strategy}: output schema errors: {[e.message for e in schema_errors]}")
                latencies.append(elapsed_ms)
                memory_peaks.append(peak)
                metric_samples.append(last_result["execution"].get("metrics", {}))
            metrics = {}
            metric_names = sorted({name for sample in metric_samples for name in sample})
            for name in metric_names:
                values = [sample.get(name, 0) for sample in metric_samples]
                metrics[name] = round(statistics.median(values), 2)
            latency = summarize_samples(latencies)
            summary = {
                "query_id": query_id,
                "query": expression,
                "strategy": strategy,
                "status": last_result["status"],
                "answer_count": len(last_result["answers"]),
                "answers": answer_signature(last_result),
                "repetitions": REPETITIONS,
                "latency_ms_median": round(latency["median"], 4),
                "latency_ms_mean": round(latency["mean"], 4),
                "latency_ms_p95": round(latency["p95"], 4),
                "peak_tracemalloc_bytes_max": max(memory_peaks),
                "peak_tracemalloc_bytes_median": round(statistics.median(memory_peaks)),
                "metrics_median": metrics,
            }
            strategy_results[strategy] = summary
            rows.append(summary)
            compare_file = OUTPUT / "comparisons" / f"{query_id.lower()}_{strategy}.json"
            compare_file.parent.mkdir(parents=True, exist_ok=True)
            # Keep the last full QueryResult as an inspectable test artifact.
            compare_file.write_text(json.dumps(last_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        fc = strategy_results["forward"]
        bc = strategy_results["backward"]
        equal_answers = fc["answers"] == bc["answers"]
        same_status = fc["status"] == bc["status"]
        parity_rows.append({
            "query_id": query_id,
            "query": expression,
            "fc_status": fc["status"],
            "bc_status": bc["status"],
            "fc_answers": fc["answer_count"],
            "bc_answers": bc["answer_count"],
            "same_status": same_status,
            "same_answer_substitutions": equal_answers,
            "parity": "PASS" if same_status and equal_answers else "FAIL",
        })
        if not (same_status and equal_answers):
            raise AssertionError(f"FC/BC mismatch for {query_id}: {fc} vs {bc}")

    report = {
        "suite": "forward_backward_inference_benchmark",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "dataset": "data/knowledge_base/facts.json + rules.json",
            "base_fact_count": len(kb.facts),
            "rule_count": len(kb.rules),
            "vocabulary_count": len(kb.vocabulary),
            "repetitions_per_strategy_query": REPETITIONS,
            "memory_method": "tracemalloc peak traced Python allocations around each full InferenceEngine.run; not whole-process RSS.",
            "latency_method": "perf_counter wall-clock around the full query call; report median, mean and empirical p95.",
            "metric_definition": {
                "FC.rule_activations": "Number of complete rule-body matches during forward closure.",
                "BC.rule_activations": "Number of rule heads successfully unified with a selected goal.",
                "attempted_unifications": "Number of fact/rule unification attempts performed by the strategy.",
                "derived_facts": "Unique new ground facts materialized; BC is query-directed and reports 0.",
            },
        },
        "comparison": parity_rows,
        "benchmark_rows": rows,
        "parity_passed": sum(row["parity"] == "PASS" for row in parity_rows),
        "parity_total": len(parity_rows),
    }
    (OUTPUT / "fc_bc_benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUTPUT / "fc_bc_benchmark.csv").open("w", newline="", encoding="utf-8-sig") as file:
        fieldnames = ["query_id", "query", "strategy", "status", "answer_count", "repetitions", "latency_ms_median", "latency_ms_mean", "latency_ms_p95", "peak_tracemalloc_bytes_max", "rule_activations", "attempted_unifications", "derived_facts", "steps", "loop_pruned"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            flat = {**row, **row.get("metrics_median", {})}
            writer.writerow({key: flat.get(key, "") for key in fieldnames})
    return report


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scenarios = run_ticket_scenarios()
    benchmark = run_benchmark()
    report = {
        "suite": "scenario_and_inference_validation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ticket_scenarios": {"passed": scenarios["passed"], "total": scenarios["scenario_count"], "ground_facts": scenarios["scenario_catalog_ground_facts"]},
        "fc_bc_benchmark": {"parity_passed": benchmark["parity_passed"], "parity_total": benchmark["parity_total"], "repetitions_per_pair": REPETITIONS},
        "outputs": [
            "outputs/test_results/ticket_scenario_results.json",
            "outputs/test_results/ticket_scenario_results.csv",
            "outputs/test_results/fc_bc_benchmark.json",
            "outputs/test_results/fc_bc_benchmark.csv",
            "outputs/test_results/scenarios/SC01.json ... SC12.json",
            "outputs/test_results/comparisons/bench-01_forward.json ... bench-03_backward.json",
        ],
    }
    (OUTPUT / "run_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
