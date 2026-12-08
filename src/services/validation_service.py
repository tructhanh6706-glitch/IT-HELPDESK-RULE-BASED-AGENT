"""JSON Schema validation helpers for service boundaries."""
from __future__ import annotations

from jsonschema import Draft202012Validator


def validate_payload(payload: dict, schema: dict) -> list[str]:
    validator = Draft202012Validator(schema)
    errors = sorted(
        validator.iter_errors(payload),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '$'}: {error.message}"
        for error in errors
    ]
