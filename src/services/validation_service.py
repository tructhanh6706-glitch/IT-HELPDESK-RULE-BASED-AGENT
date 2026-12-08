"""JSON Schema validation helpers for service boundaries."""
from __future__ import annotations

from jsonschema import Draft202012Validator


def validate_payload(payload: dict, schema: dict) -> list[str]:
    validator = Draft202012Validator(schema)
    return [error.message for error in validator.iter_errors(payload)]
