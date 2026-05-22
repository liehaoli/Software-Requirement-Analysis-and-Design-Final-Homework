from __future__ import annotations

from typing import Any


def _as_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _targets_by_id(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    targets = state.get("review_target_location_model", {}).get("targets", [])
    if not isinstance(targets, list):
        return {}
    by_id: dict[str, dict[str, Any]] = {}
    for target in targets:
        if isinstance(target, dict) and target.get("target_id"):
            by_id[str(target["target_id"])] = target
    return by_id


def _accepted_finding_ids(state: dict[str, Any]) -> set[str]:
    accepted = state.get("self_check_result", {}).get("accepted_findings", [])
    if not isinstance(accepted, list):
        return set()
    return {
        str(finding["finding_id"])
        for finding in accepted
        if isinstance(finding, dict) and finding.get("finding_id")
    }


def _rejected_findings(state: dict[str, Any]) -> list[dict[str, Any]]:
    rejected = state.get("self_check_result", {}).get("rejected_findings", [])
    return rejected if isinstance(rejected, list) else []


def _exported_result_index(state: dict[str, Any], finding: dict[str, Any]) -> int | None:
    tool_name = state.get("tool_name", state.get("run_mode", "model-driven"))
    tool_result = state.get("ccrab_tool_result", {}).get("tools", {}).get(tool_name, {})
    exported_findings = tool_result.get("findings", [])
    if not isinstance(exported_findings, list):
        return None

    file_path = finding.get("file")
    line = _as_int(finding.get("line"))
    category = finding.get("category")
    for index, exported in enumerate(exported_findings):
        if not isinstance(exported, dict):
            continue
        if (
            exported.get("file") == file_path
            and _as_int(exported.get("line")) == line
            and exported.get("type") == category
        ):
            return index
    return None


def _transformations(state: dict[str, Any]) -> list[dict[str, Any]]:
    errors = state.get("errors", [])
    warnings = state.get("warnings", [])
    run_mode = state.get("run_mode", "model-driven")

    common = [
        {
            "name": "normalize_ccrab_case",
            "input_model": "c-CRAB raw case",
            "output_model": "Canonical Review Case Model",
            "status": "completed",
            "warnings": [],
            "errors": [],
        }
    ]
    if run_mode == "pure-llm":
        common.extend(
            [
                {
                    "name": "pure_llm_review",
                    "input_model": "Canonical Review Case Model",
                    "output_model": "Review Finding Model",
                    "status": "warning" if warnings else "completed",
                    "warnings": warnings,
                    "errors": [],
                },
                {
                    "name": "convert_to_ccrab_tool_result",
                    "input_model": "Review Finding Model",
                    "output_model": "c-CRAB-compatible Tool Result",
                    "status": "failed" if errors else "completed",
                    "warnings": [],
                    "errors": errors,
                },
            ]
        )
        return common

    common.extend(
        [
            {
                "name": "build_review_context_model",
                "input_model": "Canonical Review Case Model",
                "output_model": "Review Context Model",
                "status": "warning" if any("review_context" in item for item in warnings) else "completed",
                "warnings": [item for item in warnings if "review_context" in item],
                "errors": [item for item in errors if "review_context" in item],
            },
            {
                "name": "locate_review_targets",
                "input_model": "Review Context Model",
                "output_model": "Review Target Location Model",
                "status": "warning" if any("target_location" in item for item in warnings) else "completed",
                "warnings": [item for item in warnings if "target_location" in item],
                "errors": [item for item in errors if "target_location" in item],
            },
            {
                "name": "generate_review_findings",
                "input_model": "Review Target Location Model",
                "output_model": "Review Finding Model",
                "status": "failed" if any("finding parse" in item for item in errors) else "completed",
                "warnings": [],
                "errors": [item for item in errors if "finding parse" in item],
            },
            {
                "name": "validate_and_repair",
                "input_model": "Review Finding Model",
                "output_model": "Validated Review Finding Model",
                "status": (
                    "completed"
                    if state.get("validation_repair_result", {}).get("passed", True)
                    else "failed"
                ),
                "warnings": [],
                "errors": state.get("validation_repair_result", {}).get("errors", []),
            },
            {
                "name": "self_check_findings",
                "input_model": "Validated Review Finding Model",
                "output_model": "Self-Check Model",
                "status": (
                    "completed"
                    if state.get("self_check_result", {}).get("passed", True)
                    else "warning"
                ),
                "warnings": state.get("self_check_result", {}).get("errors", []),
                "errors": [],
            },
            {
                "name": "convert_to_ccrab_tool_result",
                "input_model": "Review Finding Model",
                "output_model": "c-CRAB-compatible Tool Result",
                "status": "failed" if errors else "completed",
                "warnings": [],
                "errors": errors,
            },
        ]
    )
    return common


def build_traceability_model(state: dict[str, Any]) -> dict[str, Any]:
    canonical = state.get("canonical_case", {})
    case_id = state.get("case_id") or canonical.get("case_id")
    targets = _targets_by_id(state)
    accepted_ids = _accepted_finding_ids(state)
    findings = state.get("review_findings", {}).get("findings", [])
    if not isinstance(findings, list):
        findings = []

    links: list[dict[str, Any]] = []
    for index, finding in enumerate(findings, start=1):
        if not isinstance(finding, dict) or not finding.get("file"):
            continue
        target_id = finding.get("target_id")
        source_target = targets.get(str(target_id)) if target_id is not None else None
        exported_index = _exported_result_index(state, finding)
        finding_id = finding.get("finding_id")
        self_check_status = (
            "accepted"
            if finding_id and str(finding_id) in accepted_ids
            else "unknown"
        )
        links.append(
            {
                "trace_id": f"TR{index:03d}",
                "case_id": str(case_id),
                "target_id": str(target_id) if target_id is not None else None,
                "finding_id": str(finding_id) if finding_id is not None else None,
                "file": str(finding["file"]),
                "line": _as_int(finding.get("line")),
                "hunk_header": finding.get("hunk_header"),
                "category": str(finding.get("category", "Uncategorized")),
                "problem": finding.get("problem"),
                "evidence": finding.get("evidence"),
                "source_target": source_target,
                "exported": exported_index is not None,
                "exported_index": exported_index,
                "self_check_status": self_check_status,
                "validation_status": (
                    "passed"
                    if state.get("validation_repair_result", {}).get("passed", True)
                    else "failed"
                ),
                "prompt_keys": sorted(state.get("rendered_prompts", {}).keys()),
                "raw_output_keys": sorted(state.get("raw_outputs", {}).keys()),
            }
        )

    return {
        "case_id": str(case_id),
        "source_format": str(canonical.get("source_format", "ccrab")),
        "task_type": str(canonical.get("task_type", "agent_review")),
        "run_mode": str(state.get("run_mode", "model-driven")),
        "transformations": _transformations(state),
        "links": links,
        "dropped_findings": _rejected_findings(state),
        "warnings": state.get("warnings", []),
        "errors": state.get("errors", []),
    }

