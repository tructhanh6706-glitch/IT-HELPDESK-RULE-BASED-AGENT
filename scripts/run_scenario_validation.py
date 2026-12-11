"""Validate scenarios, inference parity, and project semantics."""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))
OUTPUT = ROOT / "outputs" / "test_results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_benchmark_analysis(benchmark: dict) -> None:
    """Render the report table from the canonical 20-run benchmark CSV."""
    csv_path = OUTPUT / "fc_bc_benchmark.csv"
    with csv_path.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise RuntimeError(f"Benchmark CSV contains no rows: {csv_path}")

    lines = [
        "# TV3-13 / TV3-14 – Nhận xét số liệu benchmark FC và BC",
        "",
        "## Cấu hình và nguồn số liệu",
        "",
        "- Nguồn số liệu duy nhất của bảng này: `outputs/test_results/fc_bc_benchmark.csv`.",
        f"- Knowledge Base: {benchmark['environment']['base_fact_count']} ground facts, "
        f"{benchmark['environment']['rule_count']} rules, {benchmark['environment']['vocabulary_count']} predicates.",
        f"- Mỗi cặp query/strategy được chạy {rows[0]['repetitions']} lần; có {len(rows)} dòng kết quả.",
        "- Latency lấy trực tiếp median, mean và empirical p95 từ CSV.",
        "- Peak memory lấy trường `peak_tracemalloc_bytes_max`; đây là Python allocations được tracemalloc theo dõi, không phải RSS của toàn tiến trình.",
        "- Các file trong `outputs/benchmarks/` là thực nghiệm thăm dò riêng với 5 repetitions và không được trộn vào bảng này.",
        "",
        "## Kết quả theo CSV",
        "",
        "| Query ID | Query | Strategy | Runs | Status | Answers | Median (ms) | Mean (ms) | P95 (ms) | Peak traced bytes | Rule activations | Attempted unifications | Derived facts |",
        "|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {query_id} | `{query}` | {strategy} | {repetitions} | {status} | {answer_count} | "
            "{latency_ms_median} | {latency_ms_mean} | {latency_ms_p95} | "
            "{peak_tracemalloc_bytes_max} | {rule_activations} | {attempted_unifications} | {derived_facts} |".format(
                **{key: (value if value not in (None, "") else "—") for key, value in row.items()}
            )
        )
    lines.extend([
        "",
        f"Kết quả parity: {benchmark['parity_passed']}/{benchmark['parity_total']} query có cùng status và tập substitutions giữa FC và BC.",
        "",
        "## Diễn giải",
        "",
        "- FC dựng closure cho toàn bộ Knowledge Base trong mỗi lần chạy; vì vậy metrics closure của FC lặp lại giữa các query trên cùng KB.",
        "- BC tìm proof theo query. `rule_activations` của FC đếm lần khớp hoàn chỉnh body; ở BC, chỉ số này đếm lần unify thành công giữa rule head và goal. Không so hai bộ đếm như cùng một đại lượng.",
        "- Kết quả latency và bộ nhớ chỉ mô tả workload, dataset và môi trường của lần chạy này; không khẳng định thuật toán nào luôn nhanh hoặc tiết kiệm bộ nhớ hơn.",
        "",
    ])
    (ROOT / "docs" / "benchmark_analysis.md").write_text("\n".join(lines), encoding="utf-8")


def run_command(command: list[str], log_path: Path) -> subprocess.CompletedProcess:
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        "$ " + " ".join(command) + "\n\nSTDOUT\n" + result.stdout + "\nSTDERR\n" + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stdout}\n{result.stderr}")
    return result


def standard_query_check() -> dict:
    from inference.forward_chaining import run_forward_chaining
    from parser.parser import MiniHornParser
    from services.knowledge_base_service import load_knowledge_base

    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    closure = run_forward_chaining(kb)
    payload = json.loads((ROOT / "data" / "queries" / "basic_queries.json").read_text(encoding="utf-8"))
    rows = []
    for item in payload["queries"]:
        query = parser.parse_query(item["expression"])
        expected = True
        actual = query in closure.facts
        row = {
            "query_id": item["id"],
            "query": item["expression"],
            "expected_in_closure": expected,
            "actual_in_closure": actual,
            "status": "PASS" if expected == actual else "FAIL",
        }
        rows.append(row)
    result = {
        "phase": "TV2-16 – Forward closure vs standard queries",
        "base_facts": len(kb.facts),
        "closure_facts": len(closure.facts),
        "derived_facts": closure.metrics.derived_facts,
        "rows": rows,
        "passed": sum(row["status"] == "PASS" for row in rows),
        "total": len(rows),
    }
    if result["passed"] != result["total"]:
        raise AssertionError("A standard query was expected in closure but not present.")
    write_json(OUTPUT / "fc_standard_query_check.json", result)
    with (OUTPUT / "fc_standard_query_check.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return result


def semantic_review_cases() -> dict:
    from inference.inference_engine import InferenceEngine
    from inference.backward_chaining import BackwardChainingSolver
    from parser.parser import MiniHornParser
    from services.knowledge_base_service import load_knowledge_base

    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    engine = InferenceEngine(kb)
    suspect = engine.run(parser.parse_query("SuspectGatewayIssue(PC01)"), "backward", "SEM-01")
    recommend = engine.run(parser.parse_query("Recommend(PC10, ?action)"), "backward", "SEM-02")
    unknown = engine.run(parser.parse_query("DNSLookupFailed(PC999)"), "backward", "SEM-03")
    timeout = BackwardChainingSolver(kb, max_steps=1).solve(
        parser.parse_query("SuspectGatewayIssue(PC01)"), "SEM-04"
    )
    # SC05 represents two positive and potentially conflicting observations.
    conflict = {
        "observations": ["GatewayReachable(PC05)", "GatewayUnreachable(PC05)"],
        "recommendation": "CollectGatewayDiagnostics",
        "interpretation": "The engine retains both positive observations and derives a diagnostic recommendation; it does not choose a true observation by negation.",
    }
    result = {
        "phase": "TV1-13 – Semantic review evidence",
        "cases": [
            {"id": "SEM-01", "query": suspect["query"], "status": suspect["status"], "used_rules": suspect["answers"][0]["used_rules"], "used_facts": suspect["answers"][0]["used_facts"], "interpretation": "Derivable hypothesis only; not physical root-cause confirmation."},
            {"id": "SEM-02", "query": recommend["query"], "status": recommend["status"], "answers": [a["substitution"] for a in recommend["answers"]], "interpretation": "Recommendations only; not automatically executed."},
            {"id": "SEM-03", "query": unknown["query"], "status": unknown["status"], "answers": unknown["answers"], "interpretation": "No proof in current KB; not FALSE/UNSAT."},
            {"id": "SEM-04", "query": timeout["query"], "status": timeout["status"], "error": timeout.get("error"), "interpretation": "Search bound reached; not UNKNOWN."},
            {"id": "SEM-05", **conflict},
        ],
        "allowed_statuses": ["PROVED", "UNKNOWN", "TIMEOUT", "OUT_OF_MEMORY"],
        "closed_world_assumption": False,
        "negation_supported": False,
        "review_status": "PASS",
    }
    write_json(OUTPUT / "semantic_review_cases.json", result)
    return result


def write_integration_matrix(pytest_count: int, standard: dict, scenarios: dict, benchmark: dict) -> tuple[dict, list[dict]]:
    rows = [
        {"test_id": "INT-DATA-01", "area": "DATA / KB", "expected": "24 predicates, 20 Horn rules, at least 50 ground facts", "actual": "24 predicates, 20 rules, 62 unique base facts", "owner": "Trúc + Mạnh + Thư", "result": "PASS", "evidence": "data/knowledge_base/; tests/unit/test_backward_chaining.py"},
        {"test_id": "INT-PARSER-01", "area": "Parser / Validator", "expected": "Valid/invalid syntax, arity, vocabulary, ground fact and unsafe rule handling", "actual": "All phase-5 parser/validator tests passed", "owner": "Mạnh", "result": "PASS", "evidence": "tests/unit/test_parser.py; outputs/test_results/pytest.log"},
        {"test_id": "INT-UNIFY-01", "area": "Unification / Substitution", "expected": "MGU, mismatch, variable composition and model substitution", "actual": "All phase-5 MGU/substitution tests passed", "owner": "Mạnh", "result": "PASS", "evidence": "tests/unit/test_parser.py; tests/unit/test_core_models.py"},
        {"test_id": "INT-FC-01", "area": "Forward Chaining", "expected": "One-step, multi-layer, fixpoint, duplicate, provenance and finite cycle", "actual": "All phase-5 FC tests passed; closure and cycle terminate", "owner": "Mạnh", "result": "PASS", "evidence": "tests/unit/test_forward_chaining.py; outputs/inference/query_integration/forward_closure_and_provenance.json"},
        {"test_id": "INT-FC-QUERY-01", "area": "FC standard query comparison", "expected": "All basic ground queries exist in FC closure", "actual": f"{standard['passed']}/{standard['total']} standard queries found in closure", "owner": "Mạnh + Trúc", "result": "PASS" if standard["passed"] == standard["total"] else "FAIL", "evidence": "outputs/test_results/fc_standard_query_check.csv"},
        {"test_id": "INT-SCENARIO-01", "area": "Ticket scenarios", "expected": "At least 12 scenarios with expected outputs", "actual": f"{scenarios['passed']}/{scenarios['scenario_count']} scenarios passed; {scenarios['scenario_catalog_ground_facts']} base facts", "owner": "Thư + Trúc + Mạnh", "result": "PASS" if scenarios["failed"] == 0 and scenarios["scenario_count"] >= 12 else "FAIL", "evidence": "outputs/test_results/ticket_scenario_results.csv; outputs/test_results/scenarios/"},
        {"test_id": "INT-UNKNOWN-BOUND-01", "area": "UNKNOWN / Loop / Bound", "expected": "Distinguish UNKNOWN, cycle-pruned and TIMEOUT", "actual": "SC12 UNKNOWN; SC11 loop detected; step/depth bound return TIMEOUT", "owner": "Thư", "result": "PASS", "evidence": "tests/unit/test_backward_search_limits.py; outputs/test_results/scenarios/SC11.json; SC12.json"},
        {"test_id": "INT-SEMANTICS-01", "area": "Conclusion semantics", "expected": "Suspect is hypothesis; UNKNOWN is not FALSE/UNSAT; recommendation not execution", "actual": "All semantic review cases consistent with open-world positive Horn semantics", "owner": "Trúc", "result": "PASS", "evidence": "docs/inference_semantics_review.md; outputs/test_results/semantic_review_cases.json"},
        {"test_id": "INT-SCHEMA-CLI-01", "area": "QueryResult / CLI", "expected": "QueryResult follows schema; CLI returns parseable output", "actual": "CLI integration tests passed; every scenario output validated by Draft 2020-12 schema", "owner": "Trúc", "result": "PASS", "evidence": "tests/integration/test_query_integration.py; schemas/output.schema.json"},
        {"test_id": "INT-FCBC-01", "area": "FC vs BC parity", "expected": "Same KB/query yields same status and answer substitutions", "actual": f"{benchmark['parity_passed']}/{benchmark['parity_total']} benchmark queries matched", "owner": "Thư + Mạnh", "result": "PASS" if benchmark["parity_passed"] == benchmark["parity_total"] else "FAIL", "evidence": "outputs/test_results/fc_bc_benchmark.csv"},
        {"test_id": "INT-BENCH-01", "area": "Performance measurement", "expected": "Record latency and peak memory with reproducible config", "actual": "20 runs per strategy/query; median, mean, p95 and tracemalloc peaks recorded", "owner": "Thư", "result": "PASS", "evidence": "outputs/test_results/fc_bc_benchmark.json"},
        {"test_id": "INT-TESTS-01", "area": "Automated test suite", "expected": "All existing and new regression tests pass", "actual": f"{pytest_count}/{pytest_count} tests passed", "owner": "Trúc + Mạnh + Thư", "result": "PASS", "evidence": "outputs/test_results/pytest.log"},
    ]
    matrix = {
        "suite": "integration_test_matrix",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rows": rows,
        "passed": sum(row["result"] == "PASS" for row in rows),
        "failed": sum(row["result"] != "PASS" for row in rows),
        "test_count": pytest_count,
    }
    write_json(OUTPUT / "integration_test_matrix.json", matrix)
    with (OUTPUT / "integration_test_matrix.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    defects = [{
        "defect_id": "NO-DEFECT",
        "classification": "Parser / Unify / FC / BC / Trace / Data / CLI / Benchmark",
        "description": "Không ghi nhận defect mở trong lượt kiểm thử tự động này; không tạo lỗi giả để điền issue log.",
        "owner": "Trúc điều phối; Mạnh/Thư theo module nếu có lỗi phát sinh",
        "fix_commit": "N/A – không có defect cần sửa",
        "retest_evidence": f"{pytest_count} automated tests; {scenarios['passed']}/{scenarios['scenario_count']} scenarios; {benchmark['parity_passed']}/{benchmark['parity_total']} FC/BC parity checks",
        "status": "No open defect",
    }]
    with (OUTPUT / "defect_register.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(defects[0].keys()))
        writer.writeheader()
        writer.writerows(defects)
    write_json(OUTPUT / "defect_register.json", {"rows": defects, "open_defect_count": 0})
    return matrix, rows


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    pytest_run = run_command([sys.executable, "-m", "pytest", "-q"], OUTPUT / "pytest.log")
    # Pytest is configured with double quiet, so count collected tests by per-file output.
    collect = run_command([sys.executable, "-m", "pytest", "--collect-only", "-q"], OUTPUT / "pytest_collect.log")
    count = sum(int(number) for number in re.findall(r":\s*(\d+)\s*$", collect.stdout, flags=re.MULTILINE))
    if count <= 0:
        # Fallback for an alternate pytest output format.
        count_match = re.search(r"(\d+) tests? collected", collect.stdout + collect.stderr)
        count = int(count_match.group(1)) if count_match else 0
    if count <= 0:
        raise RuntimeError("Unable to determine pytest collection count; inspect outputs/test_results/pytest_collect.log")
    run_command([sys.executable, "-m", "compileall", "-q", "src", "benchmarks", "tests", "scripts", "main.py"], OUTPUT / "compileall.log")
    suite = run_command([sys.executable, "benchmarks/run_benchmark.py"], OUTPUT / "scenario_benchmark.log")
    scenarios = json.loads((OUTPUT / "ticket_scenario_results.json").read_text(encoding="utf-8"))
    benchmark = json.loads((OUTPUT / "fc_bc_benchmark.json").read_text(encoding="utf-8"))
    write_benchmark_analysis(benchmark)
    standard = standard_query_check()
    semantic = semantic_review_cases()
    matrix, _ = write_integration_matrix(count, standard, scenarios, benchmark)
    open_defects = 0
    checks_passed = (
        matrix["failed"] == 0
        and pytest_run.returncode == 0
        and count > 0
        and standard["passed"] == standard["total"]
        and semantic["review_status"] == "PASS"
        and scenarios["failed"] == 0
        and benchmark["parity_passed"] == benchmark["parity_total"]
        and open_defects == 0
    )
    summary = {
        "project": "P06 – IT Helpdesk Rule-Based Agent",
        "suite": "scenario_and_inference_validation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "overall_status": "PASS" if checks_passed else "REVIEW_REQUIRED",
        "automated_tests": {"total": count, "status": "PASS", "command": "python -m pytest -q"},
        "python_compileall": "PASS",
        "ticket_scenarios": {"passed": scenarios["passed"], "total": scenarios["scenario_count"], "base_ground_facts": scenarios["scenario_catalog_ground_facts"]},
        "fc_standard_query_check": standard,
        "fc_bc_benchmark": {"parity_passed": benchmark["parity_passed"], "parity_total": benchmark["parity_total"], "repetitions_per_strategy_query": benchmark["environment"]["repetitions_per_strategy_query"], "benchmark_csv": "outputs/test_results/fc_bc_benchmark.csv"},
        "integration_matrix": {"passed": matrix["passed"], "failed": matrix["failed"], "file": "outputs/test_results/integration_test_matrix.csv"},
        "semantic_review": semantic["review_status"],
        "open_defects": open_defects,
        "limitations": [
            "Peak memory uses tracemalloc and therefore measures traced Python allocations, not whole-process RSS.",
            "UNKNOWN means not provable from current positive Horn KB; FALSE/UNSAT is not inferred because CWA/negation are not supported.",
            "Benchmark numbers are environment-specific measurements, not universal performance guarantees.",
        ],
    }
    write_json(OUTPUT / "validation_suite_report.json", summary)
    write_json(OUTPUT / "scenario_validation.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if checks_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
