from __future__ import annotations

import json
import re
from typing import Any

HUNK_HEADER_RE = re.compile(r"^@@\s+.*?\+(\d+)(?:,\d+)?\s+@@.*$", re.MULTILINE)


def extract_json_text(raw_output: str) -> str:
    if not raw_output:
        return ""
    text = raw_output.strip()
    fenced = re.findall(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced[0].strip()

    starts = [(text.find("{"), "{", "}"), (text.find("["), "[", "]")]
    starts = [(idx, open_char, close_char) for idx, open_char, close_char in starts if idx >= 0]
    if not starts:
        return text
    start, open_char, close_char = min(starts, key=lambda item: item[0])
    end = text.rfind(close_char)
    if end <= start:
        return text
    return text[start : end + 1].strip()


def parse_json_output(raw_output: str) -> tuple[dict[str, Any] | None, list[str]]:
    json_text = extract_json_text(raw_output)
    if not json_text:
        return None, ["No JSON content found"]
    try:
        parsed = json.loads(json_text)
    except json.JSONDecodeError as exc:
        return None, [f"Invalid JSON: {exc}"]
    if isinstance(parsed, list):
        return {"findings": parsed}, []
    if not isinstance(parsed, dict):
        return None, [f"Expected JSON object, got {type(parsed).__name__}"]
    return parsed, []


def _extract_hunk_header(text: Any) -> str | None:
    if not isinstance(text, str):
        return None
    match = HUNK_HEADER_RE.search(text)
    return match.group(0) if match else None


def _line_from_hunk_header(hunk_header: Any) -> int | None:
    if not isinstance(hunk_header, str):
        return None
    match = HUNK_HEADER_RE.search(hunk_header)
    if not match:
        return None
    return int(match.group(1))


def normalize_review_findings(obj: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(obj, dict):
        return {"findings": []}

    findings = obj.get("findings")
    if findings is None:
        findings = obj.get("review_findings")
    if isinstance(findings, dict):
        findings = [findings]
    if not isinstance(findings, list):
        return {"findings": []}

    normalized: list[dict[str, Any]] = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        item = dict(finding)
        if "category" not in item and "type" in item:
            item["category"] = item.pop("type")
        if "suggested_fix" not in item and "fix" in item:
            item["suggested_fix"] = item.pop("fix")
        if "suggested_test" not in item and "test" in item:
            item["suggested_test"] = item.pop("test")
        if "hunk_header" not in item:
            hunk_header = _extract_hunk_header(item.get("evidence"))
            if hunk_header:
                item["hunk_header"] = hunk_header
        if "line" not in item or item.get("line") in (None, ""):
            line = _line_from_hunk_header(item.get("hunk_header"))
            if line is not None:
                item["line"] = line
        normalized.append(item)
    return {"findings": normalized}
