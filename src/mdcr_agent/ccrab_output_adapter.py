from __future__ import annotations

from typing import Any


def _description(finding: dict[str, Any]) -> str:
    parts = [
        ("Problem", finding.get("problem")),
        ("Evidence", finding.get("evidence")),
        ("Suggested fix", finding.get("suggested_fix")),
        ("Suggested test", finding.get("suggested_test")),
    ]
    return " ".join(f"{label}: {value}" for label, value in parts if value)


def _line(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def convert_findings_to_ccrab_result(
    findings_obj: dict[str, Any],
    tool_name: str,
    raw_output_file: str | None = None,
    elapsed_seconds: float = 0.0,
    error: str | None = None,
) -> dict[str, Any]:
    findings = findings_obj.get("findings", []) if isinstance(findings_obj, dict) else []
    converted: list[dict[str, Any]] = []
    if isinstance(findings, list):
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            file_path = finding.get("file")
            line = _line(finding.get("line"))
            category = finding.get("category")
            if not file_path or line is None or not category:
                continue
            converted.append(
                {
                    "file": file_path,
                    "line": line,
                    "type": category,
                    "description": _description(finding),
                }
            )

    return {
        "tools": {
            tool_name: {
                "success": error is None,
                "num_findings": len(converted),
                "findings": converted,
                "raw_output_file": raw_output_file,
                "elapsed_seconds": elapsed_seconds,
                "error": error,
            }
        }
    }

