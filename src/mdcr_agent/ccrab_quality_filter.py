from __future__ import annotations

import json
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .case_normalizer import (
    load_jsonl_cases,
    normalize_ccrab_case,
    raw_case_id,
    raw_reference_comments,
)
from .ccrab_adapter import FIELD_ALIASES, extract_changed_files, first_present
from .harness import write_json
from .output_parser import parse_json_output
from .prompt_manager import PromptManager


TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|`[^`]+`")
HUNK_RE = re.compile(
    r"^@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@"
)
LOW_SIGNAL_RE = re.compile(
    r"^\s*(?:@\w+:\s*)?(?:lgtm|looks good|thanks|thank you|done|same here)\s*[.!:)]*\s*$",
    re.IGNORECASE,
)
STYLE_PREFIX_RE = re.compile(
    r"^\s*(?:@\w+:\s*)?(?:nit|typo|spelling|formatting|whitespace)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class QualityFilterConfig:
    judge_mode: str = "heuristic"
    min_score: float = 0.75
    min_text_tokens: int = 8
    line_tolerance: int = 5
    max_diff_chars: int | None = None
    require_line_in_diff: bool = True


def comment_text(comment: dict[str, Any]) -> str:
    for key in ["text", "body", "comment", "description"]:
        value = comment.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def comment_file(comment: dict[str, Any]) -> str | None:
    value = comment.get("path") or comment.get("file")
    return value.strip() if isinstance(value, str) and value.strip() else None


def comment_line(comment: dict[str, Any]) -> int | None:
    for key in ["line", "start_line", "original_line", "original_start_line"]:
        value = comment.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _token_count(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def _primary_reviewer_text(text: str) -> str:
    return re.split(r"\n\s*@author\s*:", text, maxsplit=1, flags=re.IGNORECASE)[0].strip()


def _hunk_count(raw_count: str | None) -> int:
    if raw_count in (None, ""):
        return 1
    return max(int(raw_count), 1)


def parse_diff_hunks(diff: str) -> dict[str, list[dict[str, Any]]]:
    hunks: dict[str, list[dict[str, Any]]] = {}
    current_file: str | None = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            files = extract_changed_files(line)
            if files:
                current_file = files[0]
                hunks.setdefault(current_file, [])
            continue
        match = HUNK_RE.match(line)
        if match and current_file:
            old_start = int(match.group(1))
            old_count = _hunk_count(match.group(2))
            new_start = int(match.group(3))
            new_count = _hunk_count(match.group(4))
            hunks.setdefault(current_file, []).append(
                {
                    "header": line,
                    "old_start": old_start,
                    "old_end": old_start + old_count - 1,
                    "new_start": new_start,
                    "new_end": new_start + new_count - 1,
                }
            )
    return hunks


def line_in_changed_hunk(
    hunks_by_file: dict[str, list[dict[str, Any]]],
    file_path: str | None,
    line: int | None,
    tolerance: int,
) -> bool:
    if not file_path or line is None:
        return False
    for hunk in hunks_by_file.get(file_path, []):
        old_match = hunk["old_start"] - tolerance <= line <= hunk["old_end"] + tolerance
        new_match = hunk["new_start"] - tolerance <= line <= hunk["new_end"] + tolerance
        if old_match or new_match:
            return True
    return False


def heuristic_comment_decision(
    comment: dict[str, Any],
    comment_index: int,
    diff_hunks: dict[str, list[dict[str, Any]]],
    changed_files: list[str],
    config: QualityFilterConfig,
) -> dict[str, Any]:
    text = comment_text(comment)
    file_path = comment_file(comment)
    line = comment_line(comment)
    reasons: list[str] = []
    critical_failure = False
    structural_failure = False
    score = 1.0

    if not text:
        reasons.append("missing review text")
        critical_failure = True
        structural_failure = True
        score = 0.0
    else:
        primary_text = _primary_reviewer_text(text)
        tokens = _token_count(primary_text)
        if tokens < config.min_text_tokens:
            reasons.append(f"short text: {tokens} tokens")
            score -= 0.35
        if LOW_SIGNAL_RE.search(primary_text):
            reasons.append("review text is only low-signal wording")
            score -= 0.7
        elif STYLE_PREFIX_RE.search(primary_text) and tokens < 16:
            reasons.append("short style-prefixed review text")
            score -= 0.2

    if not file_path:
        reasons.append("missing file/path")
        critical_failure = True
        structural_failure = True
        score -= 0.45
    elif file_path not in changed_files:
        reasons.append("comment file is not in the changed diff files")
        structural_failure = True
        score -= 0.35

    if line is None:
        reasons.append("missing usable line number")
        critical_failure = True
        structural_failure = True
        score -= 0.45
    elif config.require_line_in_diff and not line_in_changed_hunk(
        diff_hunks, file_path, line, config.line_tolerance
    ):
        reasons.append("line is not within the changed hunk tolerance")
        structural_failure = True
        score -= 0.3

    score = max(0.0, min(1.0, score))
    keep = score >= config.min_score and not critical_failure
    structurally_eligible = not structural_failure
    return {
        "comment_index": comment_index,
        "keep": keep,
        "structurally_eligible": structurally_eligible,
        "score": round(score, 4),
        "reason": "; ".join(reasons) if reasons else "passes structural proxy-eval checks",
        "file": file_path,
        "line": line,
        "text_tokens": _token_count(_primary_reviewer_text(text)),
    }


def _reference_comments_for_prompt(comments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "comment_index": index,
            "file": comment_file(comment),
            "line": comment_line(comment),
            "text": comment_text(comment),
            "diff_hunk": comment.get("diff_hunk"),
        }
        for index, comment in enumerate(comments)
    ]


def llm_comment_decisions(
    raw_case: dict[str, Any],
    comments: list[dict[str, Any]],
    llm_client: Any,
    generation_config: dict[str, Any],
    project_root: str | Path,
) -> list[dict[str, Any]]:
    canonical = normalize_ccrab_case(raw_case)
    prompt = PromptManager(Path(project_root) / "prompts").render(
        "ccrab_quality_judge_prompt.md",
        {
            "case_id": canonical["case_id"],
            "canonical_case": canonical,
            "reference_comments_json": _reference_comments_for_prompt(comments),
        },
    )
    response = llm_client.generate(prompt, "quality_judge", generation_config)
    parsed, errors = parse_json_output(response.content)
    if errors or not isinstance(parsed, dict):
        raise ValueError("quality judge parse failed: " + "; ".join(errors))
    decisions = parsed.get("comments", [])
    if not isinstance(decisions, list):
        raise ValueError("quality judge output must contain a comments list")
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(decisions):
        if not isinstance(item, dict):
            continue
        score = item.get("score", 0.0)
        normalized.append(
            {
                "comment_index": int(item.get("comment_index", index)),
                "keep": bool(item.get("keep")),
                "score": float(score) if isinstance(score, (int, float)) else 0.0,
                "reason": str(item.get("reason", "")),
            }
        )
    return normalized


def _merge_decisions(
    heuristic: list[dict[str, Any]],
    llm: list[dict[str, Any]] | None,
    config: QualityFilterConfig,
) -> list[dict[str, Any]]:
    if config.judge_mode == "heuristic" or llm is None:
        return heuristic
    llm_by_index = {item["comment_index"]: item for item in llm}
    merged: list[dict[str, Any]] = []
    for item in heuristic:
        llm_item = llm_by_index.get(item["comment_index"])
        if config.judge_mode == "llm":
            merged.append(llm_item or {**item, "keep": False, "reason": "missing LLM decision"})
            continue
        if llm_item is None:
            merged.append({**item, "keep": False, "reason": item["reason"] + "; missing LLM decision"})
            continue
        keep = (
            bool(item.get("structurally_eligible"))
            and bool(llm_item["keep"])
            and llm_item["score"] >= config.min_score
        )
        merged.append(
            {
                **item,
                "keep": keep,
                "score": round(min(float(item["score"]), float(llm_item["score"])), 4),
                "reason": f"heuristic: {item['reason']} | llm: {llm_item['reason']}",
                "llm_score": llm_item["score"],
            }
        )
    return merged


def _replace_reference_comments(raw_case: dict[str, Any], kept: list[dict[str, Any]]) -> dict[str, Any]:
    filtered = deepcopy(raw_case)
    alias, _ = first_present(filtered, FIELD_ALIASES["reference_comments"])
    if alias and "." not in alias:
        filtered[alias] = kept
    else:
        filtered["reference_review_comments"] = kept
    filtered.setdefault("metadata", {})
    if isinstance(filtered["metadata"], dict):
        filtered["metadata"]["proxy_eval_quality_filter"] = {
            "retained_reference_comments": len(kept)
        }
    return filtered


def judge_case_quality(
    raw_case: dict[str, Any],
    config: QualityFilterConfig,
    llm_client: Any | None = None,
    generation_config: dict[str, Any] | None = None,
    project_root: str | Path = ".",
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    case_id = raw_case_id(raw_case)
    try:
        canonical = normalize_ccrab_case(raw_case)
    except Exception as exc:
        report = {
            "case_id": case_id,
            "keep": False,
            "case_reasons": [f"canonicalization failed: {exc}"],
            "comments": [],
        }
        return report, None

    diff = canonical["diff"]
    comments = raw_reference_comments(raw_case)
    case_reasons: list[str] = []
    if config.max_diff_chars is not None and len(diff) > config.max_diff_chars:
        case_reasons.append(f"diff too large: {len(diff)} chars")

    changed_files = canonical.get("changed_files") or extract_changed_files(diff)
    diff_hunks = parse_diff_hunks(diff)
    heuristic = [
        heuristic_comment_decision(comment, index, diff_hunks, changed_files, config)
        for index, comment in enumerate(comments)
    ]

    llm_decisions = None
    if config.judge_mode in {"llm", "hybrid"} and not case_reasons:
        if llm_client is None:
            raise ValueError("llm_client is required for llm or hybrid judge mode")
        llm_decisions = llm_comment_decisions(
            raw_case,
            comments,
            llm_client,
            generation_config or {},
            project_root,
        )

    decisions = _merge_decisions(heuristic, llm_decisions, config)
    if case_reasons:
        decisions = [
            {
                **item,
                "keep": False,
                "reason": f"case rejected: {'; '.join(case_reasons)} | {item.get('reason', '')}",
            }
            for item in decisions
        ]
    kept_indexes = {item["comment_index"] for item in decisions if item.get("keep")}
    kept_comments = [
        comment for index, comment in enumerate(comments) if index in kept_indexes
    ]
    report = {
        "case_id": case_id,
        "keep": bool(kept_comments),
        "case_reasons": case_reasons,
        "num_comments": len(comments),
        "num_kept_comments": len(kept_comments),
        "comments": decisions,
    }
    return report, _replace_reference_comments(raw_case, kept_comments) if kept_comments else None


def filter_ccrab_quality(
    source_path: str | Path,
    output_path: str | Path,
    report_path: str | Path,
    config: QualityFilterConfig,
    llm_client: Any | None = None,
    generation_config: dict[str, Any] | None = None,
    project_root: str | Path = ".",
) -> dict[str, Any]:
    cases = load_jsonl_cases(source_path)
    kept_cases: list[dict[str, Any]] = []
    case_reports: list[dict[str, Any]] = []
    for raw_case in cases:
        report, filtered = judge_case_quality(
            raw_case,
            config,
            llm_client=llm_client,
            generation_config=generation_config,
            project_root=project_root,
        )
        case_reports.append(report)
        if filtered is not None:
            kept_cases.append(filtered)

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for case in kept_cases:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")

    summary = {
        "source_path": str(source_path),
        "output_path": str(output_path),
        "judge_mode": config.judge_mode,
        "min_score": config.min_score,
        "min_text_tokens": config.min_text_tokens,
        "line_tolerance": config.line_tolerance,
        "max_diff_chars": config.max_diff_chars,
        "require_line_in_diff": config.require_line_in_diff,
        "number_of_cases": len(cases),
        "kept_cases": len(kept_cases),
        "input_comments": sum(item["num_comments"] for item in case_reports),
        "kept_comments": sum(item["num_kept_comments"] for item in case_reports),
        "case_reports": case_reports,
    }
    write_json(report_path, summary)
    return summary
