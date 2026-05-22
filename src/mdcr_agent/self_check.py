from __future__ import annotations

from typing import Any


ALLOWED_CATEGORIES = {
    "Functional Correctness",
    "Testing",
    "Robustness",
    "Compatibility",
    "Documentation",
    "Design",
    "Error Handling",
    "Maintainability",
    "Efficiency",
    "Security",
}

GENERIC_MARKERS = {
    "looks good",
    "improve this",
    "consider improving",
    "be careful",
    "fix this",
    "bad code",
}


def _has_location(finding: dict[str, Any]) -> bool:
    return bool(finding.get("file")) and bool(finding.get("line") or finding.get("hunk_header"))


def _is_specific_text(text: Any, minimum: int = 12) -> bool:
    if not isinstance(text, str):
        return False
    stripped = text.strip()
    if len(stripped) < minimum:
        return False
    lowered = stripped.lower()
    return not any(marker in lowered for marker in GENERIC_MARKERS)


def check_findings(findings_obj: dict[str, Any]) -> dict[str, Any]:
    findings = findings_obj.get("findings", []) if isinstance(findings_obj, dict) else []
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    errors: list[str] = []

    if not isinstance(findings, list):
        return {
            "passed": False,
            "accepted_findings": [],
            "rejected_findings": [],
            "errors": ["findings must be a list"],
        }

    for index, finding in enumerate(findings):
        item_errors: list[str] = []
        if not isinstance(finding, dict):
            item_errors.append("finding must be an object")
            rejected.append({"index": index, "finding": finding, "errors": item_errors})
            errors.extend(f"finding[{index}]: {error}" for error in item_errors)
            continue

        if not _has_location(finding):
            item_errors.append("missing file and line or hunk location")
        if finding.get("category") not in ALLOWED_CATEGORIES:
            item_errors.append("invalid category")
        if not _is_specific_text(finding.get("evidence")):
            item_errors.append("missing code-based evidence")
        if not _is_specific_text(finding.get("suggested_fix")):
            item_errors.append("suggested_fix is not specific")
        if finding.get("suggested_test") and not _is_specific_text(
            finding.get("suggested_test"), minimum=8
        ):
            item_errors.append("suggested_test is not relevant or specific")
        if not _is_specific_text(finding.get("problem")):
            item_errors.append("problem is too generic")
        confidence = finding.get("confidence")
        if isinstance(confidence, (int, float)) and confidence < 0.25:
            item_errors.append("confidence is too low")

        if item_errors:
            rejected.append({"index": index, "finding": finding, "errors": item_errors})
            errors.extend(f"finding[{index}]: {error}" for error in item_errors)
        else:
            accepted.append(finding)

    return {
        "passed": not errors,
        "accepted_findings": accepted,
        "rejected_findings": rejected,
        "errors": errors,
    }
