"""Run all final handoff validations and write a machine-readable report."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/test_results"
DEMO_OUT = ROOT / "outputs/inference"
OUT.mkdir(parents=True, exist_ok=True)


def run(command: list[str], cwd: Path = ROOT, log: Path | None = None) -> tuple[int, str]:
    p = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(p.stdout, encoding="utf-8")
    return p.returncode, p.stdout


def main() -> int:
    steps = {}
    rc, out = run([sys.executable, "scripts/run_scenario_validation.py"],
                  log=OUT / "scenario_validation.log")
    suite_path = OUT / "validation_suite_report.json"
    suite = json.loads(suite_path.read_text(encoding="utf-8")) if suite_path.exists() else {}
    steps["scenario_validation"] = {
        "return_code": rc,
        "status": "PASS" if rc == 0 and suite.get("overall_status", "").startswith("PASS") else "FAIL",
        "report": str(suite_path.relative_to(ROOT)),
        "scenarios": suite.get("ticket_scenarios", {}),
        "fc_bc_benchmark": suite.get("fc_bc_benchmark", {}),
    }
    steps["compileall"] = {"status": "PASS" if suite.get("python_compileall") == "PASS" else "FAIL"}
    steps["pytest"] = suite.get("automated_tests", {"status": "FAIL", "total": 0})

    rc, out = run([sys.executable, "scripts/run_demo.py"], log=OUT / "demo.log")
    demo = json.loads((DEMO_OUT / "demo_summary.json").read_text(encoding="utf-8"))
    steps["demo"] = {"return_code": rc, "status": demo["overall_status"], "checks": demo["checks"]}

    # Validate saved user-facing QueryResult objects against the shared output contract.
    schema_report = {"checked": 0, "valid": 0, "invalid": []}
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schemas/output.schema.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        paths = sorted((ROOT / "outputs/test_results/scenarios").glob("*.json"))
        paths += [DEMO_OUT / "demo_sc08_three_layer_proof.json", DEMO_OUT / "demo_variable_query.json",
                  DEMO_OUT / "demo_unknown.json", DEMO_OUT / "demo_cycle_detection.json"]
        for path in paths:
            schema_report["checked"] += 1
            data = json.loads(path.read_text(encoding="utf-8"))
            errors_list = list(validator.iter_errors(data))
            if errors_list:
                schema_report["invalid"].append({"file": str(path.relative_to(ROOT)),
                                                  "errors": [e.message for e in errors_list[:5]]})
            else:
                schema_report["valid"] += 1
        schema_report["status"] = "PASS" if not schema_report["invalid"] else "FAIL"
    except Exception as exc:
        schema_report["status"] = "ERROR"
        schema_report["error"] = f"{type(exc).__name__}: {exc}"
    steps["output_schema"] = schema_report

    # Smoke-test the public CLI, writing one JSON QueryResult file.
    cli_path = OUT / "cli_smoke_test.json"
    rc, out = run([sys.executable, "main.py", "--query", "Recommend(PC10, ?action)",
                   "--strategy", "backward", "--pretty", "--output", str(cli_path)])
    cli_status = None
    if cli_path.exists():
        cli_status = json.loads(cli_path.read_text(encoding="utf-8")).get("status")
    steps["cli_smoke_test"] = {"return_code": rc, "output_file": str(cli_path.relative_to(ROOT)),
                               "status": "PASS" if rc == 0 and cli_status == "PROVED" else "FAIL",
                               "query_status": cli_status}

    checks_ok = (
        steps["demo"]["return_code"] == 0 and steps["demo"]["status"] == "PASS"
        and steps["scenario_validation"]["status"] == "PASS"
        and steps["compileall"]["status"] == "PASS"
        and steps["pytest"]["status"] == "PASS" and steps["pytest"]["total"] >= 1
        and steps["output_schema"].get("status") == "PASS"
        and steps["cli_smoke_test"]["status"] == "PASS"
    )
    report = {
        "project": "P06 - IT Helpdesk Rule-Based Agent",
        "suite": "project_validation",
        "overall_status": "PASS" if checks_ok else "REVIEW_REQUIRED",
        "steps": steps,
        "known_scope_limitations": [
            "The engine implements definite positive Horn clauses only; no default negation or function symbols.",
            "UNKNOWN is not FALSE/UNSAT; TIMEOUT indicates search bounds were reached.",
            "tracemalloc peak measures traced Python allocations, not process RSS.",
            "Benchmark latency and traced memory depend on runtime environment and workload."
        ]
    }
    (OUT / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if checks_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
