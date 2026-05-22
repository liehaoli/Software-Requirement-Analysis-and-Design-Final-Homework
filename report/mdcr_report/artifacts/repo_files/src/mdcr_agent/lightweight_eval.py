from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .case_normalizer import load_jsonl_cases, raw_case_id, raw_reference_comments
from .harness import safe_name, write_json


TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|`[^`]+`")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text or "")]


def _ngrams(tokens: list[str], n: int) -> Counter[tuple[str, ...]]:
    return Counter(tuple(tokens[index : index + n]) for index in range(len(tokens) - n + 1))


def sentence_bleu(candidate: str, references: list[str], max_order: int = 4) -> float:
    candidate_tokens = tokenize(candidate)
    reference_tokens = [tokenize(reference) for reference in references if reference]
    if not candidate_tokens or not reference_tokens:
        return 0.0

    precisions: list[float] = []
    for order in range(1, max_order + 1):
        candidate_ngrams = _ngrams(candidate_tokens, order)
        total = sum(candidate_ngrams.values())
        if total == 0:
            precisions.append(1.0)
            continue

        max_reference_counts: Counter[tuple[str, ...]] = Counter()
        for ref_tokens in reference_tokens:
            max_reference_counts |= _ngrams(ref_tokens, order)

        clipped = 0
        for ngram, count in candidate_ngrams.items():
            clipped += min(count, max_reference_counts.get(ngram, 0))
        # Add-one smoothing keeps useful partial matches from collapsing to zero.
        precisions.append((clipped + 1.0) / (total + 1.0))

    candidate_length = len(candidate_tokens)
    reference_lengths = [len(tokens) for tokens in reference_tokens]
    closest_reference_length = min(
        reference_lengths,
        key=lambda length: (abs(length - candidate_length), length),
    )
    brevity_penalty = (
        1.0
        if candidate_length > closest_reference_length
        else math.exp(1 - closest_reference_length / candidate_length)
    )
    return brevity_penalty * math.exp(
        sum(math.log(precision) for precision in precisions) / max_order
    )


def _reference_text(comment: dict[str, Any]) -> str:
    for key in ["text", "body", "comment", "description"]:
        value = comment.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _reference_line(comment: dict[str, Any]) -> int | None:
    for key in ["line", "start_line", "original_line", "original_start_line"]:
        value = comment.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def extract_references(raw_case: dict[str, Any]) -> list[dict[str, Any]]:
    references: list[dict[str, Any]] = []
    for comment in raw_reference_comments(raw_case):
        text = _reference_text(comment)
        path = comment.get("path") or comment.get("file")
        references.append(
            {
                "text": text,
                "file": path if isinstance(path, str) else None,
                "line": _reference_line(comment),
                "diff_hunk": comment.get("diff_hunk"),
            }
        )
    return [reference for reference in references if reference["text"]]


def _tool_result(result: dict[str, Any], tool_name: str | None) -> dict[str, Any]:
    tools = result.get("tools")
    if not isinstance(tools, dict) or not tools:
        return {}
    if tool_name:
        tool_result = tools.get(tool_name)
        return tool_result if isinstance(tool_result, dict) else {}
    if len(tools) == 1:
        only = next(iter(tools.values()))
        return only if isinstance(only, dict) else {}
    return {}


def extract_predictions(result: dict[str, Any], tool_name: str | None = None) -> list[dict[str, Any]]:
    tool_result = _tool_result(result, tool_name)
    findings = tool_result.get("findings", [])
    if not isinstance(findings, list):
        return []
    predictions: list[dict[str, Any]] = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        line = finding.get("line")
        predictions.append(
            {
                "text": finding.get("description") if isinstance(finding.get("description"), str) else "",
                "file": finding.get("file") if isinstance(finding.get("file"), str) else None,
                "line": line if isinstance(line, int) else int(line) if isinstance(line, str) and line.isdigit() else None,
                "type": finding.get("type"),
            }
        )
    return predictions


def location_matches(
    prediction: dict[str, Any],
    reference: dict[str, Any],
    line_tolerance: int = 5,
) -> bool:
    if not prediction.get("file") or not reference.get("file"):
        return False
    if prediction["file"] != reference["file"]:
        return False
    pred_line = prediction.get("line")
    ref_line = reference.get("line")
    if pred_line is None or ref_line is None:
        return True
    return abs(int(pred_line) - int(ref_line)) <= line_tolerance


def evaluate_case(
    raw_case: dict[str, Any],
    result: dict[str, Any],
    tool_name: str | None = None,
    line_tolerance: int = 5,
) -> dict[str, Any]:
    references = extract_references(raw_case)
    predictions = extract_predictions(result, tool_name)
    reference_texts = [reference["text"] for reference in references]

    prediction_bleu_scores = [
        sentence_bleu(prediction["text"], reference_texts) for prediction in predictions
    ]
    matched_reference_indexes: set[int] = set()
    location_correct = 0
    for prediction in predictions:
        prediction_matched = False
        for reference_index, reference in enumerate(references):
            if location_matches(prediction, reference, line_tolerance):
                prediction_matched = True
                matched_reference_indexes.add(reference_index)
        if prediction_matched:
            location_correct += 1

    num_predictions = len(predictions)
    location_precision = location_correct / num_predictions if num_predictions else 0.0
    reference_location_matched = len(matched_reference_indexes)
    reference_location_recall = (
        reference_location_matched / len(references) if references else 0.0
    )
    return {
        "case_id": raw_case_id(raw_case),
        "bleu": (
            sum(prediction_bleu_scores) / len(prediction_bleu_scores)
            if prediction_bleu_scores
            else 0.0
        ),
        "location_accuracy": location_precision,
        "location_precision": location_precision,
        "location_correct": location_correct,
        "reference_location_matched": reference_location_matched,
        "reference_location_recall": reference_location_recall,
        "num_predictions": num_predictions,
        "num_reference_comments": len(references),
    }


def _load_result(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def find_result_file(results_path: str | Path, case_id: str, tool_name: str | None = None) -> Path | None:
    root = Path(results_path)
    if root.is_file():
        return root
    safe_case = safe_name(case_id)
    candidates = [root / safe_case / "result.json"]
    if tool_name:
        candidates.extend(
            [
                root / tool_name / safe_case / "result.json",
                root / safe_name(tool_name) / safe_case / "result.json",
            ]
        )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    matches = list(root.rglob(f"{safe_case}/result.json"))
    return matches[0] if matches else None


def evaluate_results(
    cases_path: str | Path,
    results_path: str | Path,
    output_path: str | Path | None = None,
    tool_name: str | None = None,
    line_tolerance: int = 5,
) -> dict[str, Any]:
    cases = load_jsonl_cases(cases_path)
    per_case: list[dict[str, Any]] = []
    missing_results: list[str] = []

    for raw_case in cases:
        case_id = raw_case_id(raw_case)
        result_file = find_result_file(results_path, case_id, tool_name)
        if result_file is None:
            missing_results.append(case_id)
            continue
        per_case.append(
            evaluate_case(raw_case, _load_result(result_file), tool_name, line_tolerance)
        )

    total_predictions = sum(item["num_predictions"] for item in per_case)
    total_location_correct = sum(item["location_correct"] for item in per_case)
    total_reference_location_matched = sum(
        item["reference_location_matched"] for item in per_case
    )
    total_reference_comments = sum(item["num_reference_comments"] for item in per_case)
    cases_with_predictions = sum(1 for item in per_case if item["num_predictions"] > 0)
    report = {
        "metric_scope": "lightweight_reference_comment_eval",
        "note": "BLEU and location metrics are proxy metrics, not official c-CRAB pass rate.",
        "line_tolerance": line_tolerance,
        "number_of_cases": len(cases),
        "number_of_evaluated_cases": len(per_case),
        "missing_result_case_ids": missing_results,
        "bleu": (
            sum(item["bleu"] for item in per_case) / len(per_case)
            if per_case
            else 0.0
        ),
        "location_accuracy": (
            total_location_correct / total_predictions if total_predictions else 0.0
        ),
        "location_precision": (
            total_location_correct / total_predictions if total_predictions else 0.0
        ),
        "case_location_accuracy": (
            sum(item["location_accuracy"] for item in per_case) / len(per_case)
            if per_case
            else 0.0
        ),
        "reference_location_recall": (
            total_reference_location_matched / total_reference_comments
            if total_reference_comments
            else 0.0
        ),
        "case_reference_location_recall": (
            sum(item["reference_location_recall"] for item in per_case) / len(per_case)
            if per_case
            else 0.0
        ),
        "prediction_coverage": (
            cases_with_predictions / len(per_case) if per_case else 0.0
        ),
        "total_predictions": total_predictions,
        "total_location_correct": total_location_correct,
        "total_reference_location_matched": total_reference_location_matched,
        "total_reference_comments": total_reference_comments,
        "cases_with_predictions": cases_with_predictions,
        "per_case": per_case,
    }
    if output_path is not None:
        write_json(output_path, report)
    return report
