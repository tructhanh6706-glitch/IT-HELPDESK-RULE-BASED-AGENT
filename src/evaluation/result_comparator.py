"""Compare FC closure answers against the independent SLD query solver."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from core.term import Constant, Variable
from core.unification import unify
from inference.backward_chaining import BackwardChainingSolver
from inference.forward_chaining import ForwardResult, run_forward_chaining
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base


def _predicate_text(predicate) -> str:
    args = [arg.value if isinstance(arg, Constant) else arg.name for arg in predicate.args]
    return f"{predicate.name}({', '.join(args)})"


def _fc_answers(query, closure: ForwardResult) -> list[dict[str, str]]:
    variable_names = sorted({arg.name for arg in query.args if isinstance(arg, Variable)})
    answers: set[tuple[tuple[str, str], ...]] = set()
    for fact in closure.facts:
        if fact.name != query.name or fact.arity != query.arity:
            continue
        theta = unify(query, fact)
        if theta is None:
            continue
        substitution = theta.to_strings(set(variable_names))
        answers.add(tuple(sorted(substitution.items())))
    return [dict(answer) for answer in sorted(answers)]


def _difference(expected: list[dict[str, str]], actual: list[dict[str, str]]) -> dict:
    expected_set = {tuple(sorted(answer.items())) for answer in expected}
    actual_set = {tuple(sorted(answer.items())) for answer in actual}
    expected_only = [dict(answer) for answer in sorted(expected_set - actual_set)]
    actual_only = [dict(answer) for answer in sorted(actual_set - expected_set)]
    if not expected_only and not actual_only:
        explanation = "Khớp: mọi nghiệm SLD đều có trong closure FC và không có nghiệm dư."
    elif expected_only and not actual_only:
        explanation = "FC thiếu nghiệm mà SLD tìm được; cần kiểm tra rule activation, phép thế hoặc fixpoint."
    elif actual_only and not expected_only:
        explanation = "FC có nghiệm SLD chưa trả về; cần kiểm tra bound/loop control hoặc lỗi tìm kiếm BC."
    else:
        explanation = "Hai chiến lược khác nhau ở cả nghiệm thiếu và nghiệm dư; cần đối chiếu proof/provenance."
    return {
        "matches": not expected_only and not actual_only,
        "expected_only": expected_only,
        "actual_only": actual_only,
        "explanation": explanation,
    }


def build_comparison() -> dict:
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    closure = run_forward_chaining(kb)
    backward = BackwardChainingSolver(kb)
    rows = []

    for filename in ("basic_queries.json", "variable_queries.json"):
        payload = json.loads((ROOT / "data" / "queries" / filename).read_text(encoding="utf-8"))
        for item in payload["queries"]:
            query = parser.parse_query(item["expression"])
            expected_result = backward.solve(query, query_id=item["id"])
            expected = sorted(
                (answer["substitution"] for answer in expected_result["answers"]),
                key=lambda answer: tuple(sorted(answer.items())),
            )
            actual = _fc_answers(query, closure)
            difference = _difference(expected, actual)
            rows.append({
                "query_id": item["id"],
                "expression": item["expression"],
                "expected_status": expected_result["status"],
                "actual_status": "PROVED" if actual else "UNKNOWN",
                "expected_answers": expected,
                "actual_answers": actual,
                **difference,
            })

    metrics = closure.metrics
    return {
        "title": "Forward chaining vs standard queries",
        "expected_source": "Backward Chaining/SLD on the same Knowledge Base",
        "closure": {
            "initial_facts": len(kb.facts),
            "closure_facts": len(closure.facts),
            "derived_facts": metrics.derived_facts,
            "rule_activations": metrics.rule_activations,
            "attempted_unifications": metrics.attempted_unifications,
        },
        "query_count": len(rows),
        "all_match": all(row["matches"] and row["expected_status"] == row["actual_status"] for row in rows),
        "queries": rows,
    }


def _markdown(report: dict) -> str:
    closure = report["closure"]
    lines = [
        "# Đối chiếu Forward Chaining với query chuẩn",
        "",
        "**Expected:** kết quả Backward Chaining/SLD trên cùng Knowledge Base.  ",
        "**Actual:** nghiệm lấy bằng cách hợp nhất từng query với các fact trong closure FC.",
        "",
        (f"Closure: {closure['initial_facts']} facts ban đầu, "
         f"{closure['derived_facts']} facts suy ra, "
         f"{closure['closure_facts']} facts tổng; "
         f"{closure['rule_activations']} rule activations; "
         f"{closure['attempted_unifications']} attempted unifications."),
        "",
        "| Query | Expected (SLD) | Actual (FC) | Đối chiếu / giải thích |",
        "|---|---|---|---|",
    ]
    for row in report["queries"]:
        expected = f"{row['expected_status']}: `{json.dumps(row['expected_answers'], ensure_ascii=False)}`"
        actual = f"{row['actual_status']}: `{json.dumps(row['actual_answers'], ensure_ascii=False)}`"
        outcome = "ĐẠT" if row["matches"] and row["expected_status"] == row["actual_status"] else "KHÁC"
        lines.append(
            f"| `{row['query_id']}` `{row['expression']}` | {expected} | {actual} | "
            f"{outcome} — {row['explanation']} |"
        )
    lines += ["", f"Kết quả chung: **{'ĐẠT' if report['all_match'] else 'CẦN RÀ SOÁT'}**.", ""]
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    report = build_comparison()
    output_dir = ROOT / "outputs" / "benchmarks"
    output_dir.mkdir(exist_ok=True)
    (output_dir / "inference_comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "inference_comparison.md").write_text(_markdown(report), encoding="utf-8")
    print(_markdown(report))
    print("\nSaved outputs/benchmarks/inference_comparison.json and outputs/benchmarks/inference_comparison.md")
    return 0 if report["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
