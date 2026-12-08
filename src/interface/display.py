"""Human-readable formatting for CLI query results."""
from __future__ import annotations


def format_query_result(result: dict) -> str:
    lines = [f"Status: {result.get('status', 'UNKNOWN')}"]
    for answer in result.get("answers", []):
        substitution = answer.get("substitution", {})
        rendered = ", ".join(f"{key} = {value}" for key, value in sorted(substitution.items()))
        lines.append("Answer: " + (rendered or "proved"))
    return "\n".join(lines)
