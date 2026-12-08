"""Deterministic helpers for summarizing benchmark samples."""
from __future__ import annotations

import math
import statistics
from collections.abc import Sequence


def summarize_samples(values: Sequence[float]) -> dict[str, float]:
    if not values:
        raise ValueError("At least one measurement is required.")
    ordered = sorted(values)
    p95_index = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return {"median": statistics.median(ordered), "mean": statistics.mean(ordered), "p95": ordered[p95_index]}
