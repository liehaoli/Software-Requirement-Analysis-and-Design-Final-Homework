from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator


def validate_with_schema(obj: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(obj), key=lambda err: list(err.path))
    formatted: list[str] = []
    for error in errors:
        location = ".".join(str(part) for part in error.path) or "<root>"
        formatted.append(f"{location}: {error.message}")
    return formatted


def should_retry(errors: list[str], retry_count: int, max_retries: int) -> bool:
    return bool(errors) and retry_count < max_retries


def build_repair_prompt(schema_name: str, errors: list[str], raw_output: str) -> str:
    error_text = "\n".join(f"- {error}" for error in errors) or "- Unknown validation error"
    return (
        "Repair the structured model output so it validates against "
        f"{schema_name}. Return only JSON.\n\n"
        "Validation errors:\n"
        f"{error_text}\n\n"
        "Raw output:\n"
        f"{raw_output}\n"
    )

