"""Load benchmark settings and query fixtures from a project root."""
from __future__ import annotations

from pathlib import Path
from utils.config import load_config
from utils.json_handler import read_json


def load_benchmark_definition(project_root: str | Path) -> tuple[dict, list[dict]]:
    root = Path(project_root)
    config = load_config(root / "benchmarks" / "benchmark_config.json")
    dataset = read_json(root / config["dataset_file"])
    query_path = root / dataset["query_file"]
    query_payload = read_json(query_path)
    queries = query_payload.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("Benchmark dataset must contain a non-empty 'queries' list.")
    return config, queries
