import json
import subprocess
import sys
from pathlib import Path
from jsonschema import Draft202012Validator
from parser.parser import MiniHornParser
from inference.inference_engine import InferenceEngine
from services.kb_loader import load_knowledge_base

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/output.schema.json").read_text(encoding="utf-8"))


def test_both_strategies_return_schema_valid_equivalent_answers():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    query = parser.parse_query("Recommend(PC10, ?action)")
    forward = InferenceEngine(kb).run(query, "forward", "INT-FC")
    backward = InferenceEngine(kb).run(query, "backward", "INT-BC")
    validator = Draft202012Validator(SCHEMA)
    assert not list(validator.iter_errors(forward))
    assert not list(validator.iter_errors(backward))
    assert forward["status"] == backward["status"] == "PROVED"
    assert {x["substitution"]["?action"] for x in forward["answers"]} == {
        x["substitution"]["?action"] for x in backward["answers"]
    }


def test_status_contract_does_not_expose_false_or_unsat_as_absence_inference():
    statuses = SCHEMA["properties"]["status"]["enum"]
    assert "UNKNOWN" in statuses
    assert "FALSE" not in statuses
    assert "UNSAT" not in statuses


def test_cli_default_mode_writes_valid_query_results(tmp_path):
    output = tmp_path / "cli_phase5.json"
    process = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "--output", str(output), "--pretty"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    payload = json.loads(output.read_text(encoding="utf-8"))
    results = payload["results"] if isinstance(payload, dict) and "results" in payload else [payload]
    validator = Draft202012Validator(SCHEMA)
    assert results
    for result in results:
        assert not list(validator.iter_errors(result))


def test_backward_metrics_include_benchmark_counters():
    from inference.backward_chaining import BackwardChainingSolver
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb).solve(
        parser.parse_query("Recommend(PC10, ?action)"), "METRICS-BC"
    )
    metrics = result["execution"]["metrics"]
    assert metrics["attempted_unifications"] > 0
    assert metrics["rule_activations"] > 0
    assert metrics["derived_facts"] == 0
