"""Answer-set parity metrics shared by inference evaluations."""
from __future__ import annotations


def compare_answers(expected: list[dict], actual: list[dict]) -> dict[str, object]:
    expected_set = {tuple(sorted(item.items())) for item in expected}
    actual_set = {tuple(sorted(item.items())) for item in actual}
    return {
        "matches": expected_set == actual_set,
        "expected_only": [dict(item) for item in sorted(expected_set - actual_set)],
        "actual_only": [dict(item) for item in sorted(actual_set - expected_set)],
    }
