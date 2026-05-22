from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ccrab_adapter import CCRABAdapter, FIELD_ALIASES, first_present, stable_case_hash
from .retry import validate_with_schema


def normalize_ccrab_case(
    raw_case: dict[str, Any],
    review_case_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    canonical = CCRABAdapter().normalize(raw_case)
    if review_case_schema is not None:
        errors = validate_with_schema(canonical, review_case_schema)
        if errors:
            raise ValueError("Canonical case failed schema validation: " + "; ".join(errors))
    return canonical


def raw_case_id(raw_case: dict[str, Any]) -> str:
    _, value = first_present(raw_case, FIELD_ALIASES["case_id"])
    return str(value) if value else stable_case_hash(raw_case)


def raw_case_diff(raw_case: dict[str, Any]) -> str:
    _, value = first_present(raw_case, FIELD_ALIASES["diff"])
    return value if isinstance(value, str) else ""


def raw_reference_comments(raw_case: dict[str, Any]) -> list[dict[str, Any]]:
    _, value = first_present(raw_case, FIELD_ALIASES["reference_comments"])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def load_jsonl_cases(path: str | Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8-sig", errors="replace") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                case = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_number}: {exc}") from exc
            if not isinstance(case, dict):
                raise ValueError(f"JSONL line {line_number} must be an object")
            cases.append(case)
    return cases


def select_raw_case(cases: list[dict[str, Any]], case_id: str) -> dict[str, Any]:
    for case in cases:
        if raw_case_id(case) == case_id:
            return case
    raise KeyError(f"Case id not found: {case_id}")
