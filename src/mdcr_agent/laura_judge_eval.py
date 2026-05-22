from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .case_normalizer import load_jsonl_cases, normalize_ccrab_case, raw_case_id
from .harness import write_json
from .lightweight_eval import (
    extract_predictions,
    extract_references,
    find_result_file,
)
from .output_parser import parse_json_output
from .prompt_manager import PromptManager


LAURA_DIMENSIONS = [
    "readability",
    "relevance",
    "brevity",
    "sufficiency",
    "operability",
]
LAURA_CATEGORIES = {"Instrumental", "Helpful", "Uncertain", "Misleading"}


@dataclass(frozen=True)
class LauraJudgeConfig:
    max_diff_chars: int = 6000
    template_name: str = "laura_judge_prompt.md"


def _clip_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n...[diff truncated for judge prompt]..."


def _references_for_prompt(raw_case: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "reference_index": index,
            "file": reference.get("file"),
            "line": reference.get("line"),
            "text": reference.get("text"),
            "diff_hunk": reference.get("diff_hunk"),
        }
        for index, reference in enumerate(extract_references(raw_case))
    ]


def _predictions_for_prompt(
    result: dict[str, Any],
    tool_name: str | None,
) -> list[dict[str, Any]]:
    return [
        {
            "finding_index": index,
            "file": prediction.get("file"),
            "line": prediction.get("line"),
            "type": prediction.get("type"),
            "text": prediction.get("text"),
        }
        for index, prediction in enumerate(extract_predictions(result, tool_name))
    ]


def _normalize_judge_output(
    obj: dict[str, Any],
    case_id: str,
    provider: str,
    model: str,
) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    raw_scores = obj.get("scores", {})
    if not isinstance(raw_scores, dict):
        raw_scores = {}
        errors.append("scores must be an object")

    scores: dict[str, int] = {}
    for dimension in LAURA_DIMENSIONS:
        value = raw_scores.get(dimension)
        if isinstance(value, bool):
            value = None
        if isinstance(value, (int, float)):
            clipped = int(max(1, min(5, round(value))))
            scores[dimension] = clipped
        else:
            scores[dimension] = 1
            errors.append(f"missing or invalid score: {dimension}")

    category = obj.get("human_category")
    if category not in LAURA_CATEGORIES:
        category = "Uncertain"
        errors.append("missing or invalid human_category")

    def _binary(name: str, expected: int) -> int:
        value = obj.get(name)
        if value in {0, 1}:
            return int(value)
        errors.append(f"missing or invalid {name}; derived from category")
        return expected

    i_expected = 1 if category == "Instrumental" else 0
    ih_expected = 1 if category in {"Instrumental", "Helpful"} else 0
    m_expected = 1 if category == "Misleading" else 0
    finding_assessments = obj.get("finding_assessments", [])
    if not isinstance(finding_assessments, list):
        finding_assessments = []
        errors.append("finding_assessments must be a list")

    return (
        {
            "case_id": str(obj.get("case_id") or case_id),
            "scores": scores,
            "human_category": category,
            "i_score": _binary("i_score", i_expected),
            "ih_score": _binary("ih_score", ih_expected),
            "m_score": _binary("m_score", m_expected),
            "rationale": str(obj.get("rationale", "")),
            "finding_assessments": [
                item for item in finding_assessments if isinstance(item, dict)
            ],
            "judge_provider": provider,
            "judge_model": model,
        },
        errors,
    )


def judge_case_with_laura_rubric(
    raw_case: dict[str, Any],
    result: dict[str, Any],
    tool_name: str | None,
    llm_client: Any,
    generation_config: dict[str, Any],
    project_root: str | Path,
    config: LauraJudgeConfig | None = None,
) -> dict[str, Any]:
    judge_config = config or LauraJudgeConfig()
    canonical = normalize_ccrab_case(raw_case)
    case_id = canonical["case_id"]
    references = _references_for_prompt(raw_case)
    predictions = _predictions_for_prompt(result, tool_name)
    prompt = PromptManager(Path(project_root) / "prompts").render(
        judge_config.template_name,
        {
            "case_id": case_id,
            "case_metadata_json": {
                "repository": canonical.get("repository"),
                "pull_request_title": canonical.get("pull_request_title"),
                "pull_request_description": canonical.get("pull_request_description"),
            },
            "diff": _clip_text(canonical["diff"], judge_config.max_diff_chars),
            "reference_comments_json": references,
            "candidate_findings_json": predictions,
        },
    )
    response = llm_client.generate(prompt, "laura_judge", generation_config)
    parsed, parse_errors = parse_json_output(response.content)
    if parse_errors or not isinstance(parsed, dict):
        return {
            "case_id": case_id,
            "success": False,
            "errors": parse_errors or ["judge output was not a JSON object"],
            "raw_output": response.content,
            "num_reference_comments": len(references),
            "num_predictions": len(predictions),
            "judge_provider": response.provider,
            "judge_model": response.model,
        }

    normalized, output_errors = _normalize_judge_output(
        parsed,
        case_id=case_id,
        provider=response.provider,
        model=response.model,
    )
    normalized.update(
        {
            "success": not output_errors,
            "errors": output_errors,
            "num_reference_comments": len(references),
            "num_predictions": len(predictions),
        }
    )
    return normalized


def _load_result(path: Path) -> dict[str, Any]:
    import json

    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, dict) else {}


def summarize_laura_judgments(per_case: list[dict[str, Any]]) -> dict[str, Any]:
    successful = [item for item in per_case if item.get("success")]
    category_counts = {category: 0 for category in sorted(LAURA_CATEGORIES)}
    for item in successful:
        category = item.get("human_category")
        if category in category_counts:
            category_counts[category] += 1

    def _avg_score(name: str) -> float:
        if not successful:
            return 0.0
        return sum(item.get("scores", {}).get(name, 0) for item in successful) / len(successful)

    return {
        "number_of_judged_cases": len(successful),
        "average_scores": {
            dimension: _avg_score(dimension) for dimension in LAURA_DIMENSIONS
        },
        "average_i_score": (
            sum(item.get("i_score", 0) for item in successful) / len(successful)
            if successful
            else 0.0
        ),
        "average_ih_score": (
            sum(item.get("ih_score", 0) for item in successful) / len(successful)
            if successful
            else 0.0
        ),
        "average_m_score": (
            sum(item.get("m_score", 0) for item in successful) / len(successful)
            if successful
            else 0.0
        ),
        "category_counts": category_counts,
    }


def judge_results_with_laura_rubric(
    cases_path: str | Path,
    results_path: str | Path,
    output_path: str | Path,
    tool_name: str | None,
    llm_client: Any,
    generation_config: dict[str, Any],
    project_root: str | Path,
    config: LauraJudgeConfig | None = None,
) -> dict[str, Any]:
    cases = load_jsonl_cases(cases_path)
    per_case: list[dict[str, Any]] = []
    missing_result_case_ids: list[str] = []
    for raw_case in cases:
        case_id = raw_case_id(raw_case)
        result_file = find_result_file(results_path, case_id, tool_name)
        if result_file is None:
            missing_result_case_ids.append(case_id)
            continue
        try:
            per_case.append(
                judge_case_with_laura_rubric(
                    raw_case=raw_case,
                    result=_load_result(result_file),
                    tool_name=tool_name,
                    llm_client=llm_client,
                    generation_config=generation_config,
                    project_root=project_root,
                    config=config,
                )
            )
        except Exception as exc:
            per_case.append(
                {
                    "case_id": case_id,
                    "success": False,
                    "errors": [str(exc)],
                    "type": type(exc).__name__,
                }
            )

    summary = summarize_laura_judgments(per_case)
    report = {
        "metric_scope": "laura_style_llm_as_judge",
        "note": "LLM-as-judge scores are proxy quality judgments, not official c-CRAB pass rate.",
        "rubric_dimensions": LAURA_DIMENSIONS,
        "category_labels": sorted(LAURA_CATEGORIES),
        "number_of_cases": len(cases),
        "number_of_evaluated_cases": len(per_case),
        "missing_result_case_ids": missing_result_case_ids,
        **summary,
        "per_case": per_case,
    }
    write_json(output_path, report)
    return report
