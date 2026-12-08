"""Compare FC and BC on identical queries and record how each metric is counted."""
import json
from statistics import median
from time import perf_counter
import tracemalloc

from compare_tv2_forward_queries import ROOT, _fc_answers
from inference.backward_chaining import BackwardChainingSolver
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base


def measure(operation):
    times = []
    for _ in range(5):
        start = perf_counter()
        operation()
        times.append((perf_counter() - start) * 1000)
    tracemalloc.start()
    try:
        result = operation()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return result, {"median_ms": round(median(times), 4), "peak_python_bytes": peak}


def benchmark():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    rows = []
    for name in ("basic_queries.json", "variable_queries.json"):
        queries = json.loads((ROOT / "data/queries" / name).read_text(encoding="utf-8"))
        for item in queries["queries"]:
            query = parser.parse_query(item["expression"])

            def forward():
                closure = run_forward_chaining(kb)
                return closure, _fc_answers(query, closure)

            def backward():
                return BackwardChainingSolver(kb).solve(query, item["id"])

            (closure, fc_answers), fc_measurement = measure(forward)
            result, bc_measurement = measure(backward)
            counts = {"attempted_unifications": 0, "rule_head_matches": 0}

            def count_event(event):
                if event["event"] in {"fact_attempt", "rule_attempt"}:
                    counts["attempted_unifications"] += 1
                if event["event"] == "rule_attempt" and event["matched"]:
                    counts["rule_head_matches"] += 1

            BackwardChainingSolver(kb, trace=count_event).solve(query, item["id"])
            bc_answers = [answer["substitution"] for answer in result["answers"]]
            assert result["status"] == ("PROVED" if fc_answers else "UNKNOWN")
            assert sorted(sorted(a.items()) for a in fc_answers) == sorted(sorted(a.items()) for a in bc_answers)
            rows.append({
                "query_id": item["id"],
                "query": item["expression"],
                "status": result["status"],
                "answers": bc_answers,
                "forward": {**fc_measurement,
                            "rule_activations": closure.metrics.rule_activations,
                            "attempted_unifications": closure.metrics.attempted_unifications,
                            "derived_facts": closure.metrics.derived_facts},
                "backward": {**bc_measurement, **counts},
            })
    return {
        "configuration": {
            "repetitions": 5,
            "backward_max_depth": 80,
            "backward_max_steps": 20000,
            "facts": len(kb.facts),
            "rules": len(kb.rules),
            "timing": "FC rebuilds closure and matches the query per run. BC searches and builds proofs per query.",
            "memory": "Peak Python allocations during a separate run with tracemalloc, excluding KB loading.",
            "counts": "FC counters cover closure construction. BC counts goal unifications and rule head matches. Rule head matches differ from FC full-body activations. BC does not materialize a closure.",
        },
        "queries": rows,
    }


if __name__ == "__main__":
    output = ROOT / "outputs" / "tv3_benchmark.json"
    report = benchmark()
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# So sánh Forward Chaining và Backward Chaining",
        "",
        "Sáu truy vấn có cùng trạng thái và tập nghiệm trên cùng cơ sở tri thức.",
        "",
        "| Truy vấn | Trạng thái | Nghiệm | FC trung vị (ms) | BC trung vị (ms) | FC đỉnh (byte) | BC đỉnh (byte) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["queries"]:
        fc, bc = row["forward"], row["backward"]
        lines.append(
            f"| {row['query_id']} | {row['status']} | {len(row['answers'])} | "
            f"{fc['median_ms']:.4f} | {bc['median_ms']:.4f} | "
            f"{fc['peak_python_bytes']} | {bc['peak_python_bytes']} |"
        )
    lines.extend([
        "",
        "Thời gian là trung vị của 5 lần chạy. FC dựng closure cho mỗi query. "
        "Đỉnh bộ nhớ là số byte cấp phát Python đo bằng tracemalloc trong lần chạy riêng.",
        "",
        "Chi tiết cấu hình và số lượt hợp nhất có trong [JSON benchmark](tv3_benchmark.json).",
    ])
    output.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(output)
