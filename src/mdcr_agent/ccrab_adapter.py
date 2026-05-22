from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from typing import Any


class CCRABAdapterError(ValueError):
    pass


FIELD_ALIASES: dict[str, list[str]] = {
    "case_id": ["case_id", "instance_id", "id"],
    "repository": ["repository", "repo", "repo_name"],
    "pull_request_id": ["pull_request_id", "pr_id", "pull_number", "number"],
    "pull_request_title": [
        "pull_request_title",
        "pr_title",
        "pull_request.title",
        "title",
    ],
    "pull_request_description": [
        "pull_request_description",
        "pr_body",
        "pull_request.body",
        "body",
    ],
    "diff": [
        "diff",
        "patch",
        "pr_diff",
        "pull_request_diff",
        "commit_to_review.patch_to_review",
    ],
    "reference_comments": [
        "reference_review_comments",
        "reference_comments",
        "review_comments",
        "comments",
    ],
    "available_tests": ["available_tests", "tests", "testgen", "generated_tests"],
}


def stable_case_hash(raw_case: dict[str, Any]) -> str:
    payload = json.dumps(raw_case, sort_keys=True, ensure_ascii=False, default=str)
    return "ccrab-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def get_path(obj: dict[str, Any], path: str) -> Any:
    current: Any = obj
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def first_present(raw_case: dict[str, Any], aliases: list[str]) -> tuple[str | None, Any]:
    for alias in aliases:
        value = get_path(raw_case, alias) if "." in alias else raw_case.get(alias)
        if value not in (None, ""):
            return alias, value
    return None, None


def extract_changed_files(diff: str) -> list[str]:
    files: list[str] = []
    for match in re.finditer(r"^diff --git a/(.*?) b/(.*?)$", diff, flags=re.MULTILINE):
        path = match.group(2)
        if path not in files:
            files.append(path)
    return files


class CCRABAdapter:
    source_format = "ccrab"
    task_type = "agent_review"

    def normalize(self, raw_case: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(raw_case, dict):
            raise CCRABAdapterError("c-CRAB case must be a JSON object")

        original_case = deepcopy(raw_case)
        recognized: dict[str, str] = {}
        values: dict[str, Any] = {}

        for canonical_name, aliases in FIELD_ALIASES.items():
            alias, value = first_present(raw_case, aliases)
            if alias:
                recognized[canonical_name] = alias
                values[canonical_name] = value

        case_id = values.get("case_id") or stable_case_hash(raw_case)
        diff = values.get("diff")
        if not isinstance(diff, str) or not diff.strip():
            raise CCRABAdapterError("Missing required c-CRAB diff/patch field")

        changed_files = raw_case.get("changed_files")
        if changed_files is None:
            changed_files = extract_changed_files(diff)

        return {
            "case_id": str(case_id),
            "source_format": self.source_format,
            "task_type": self.task_type,
            "repository": values.get("repository"),
            "pull_request_id": values.get("pull_request_id"),
            "pull_request_title": values.get("pull_request_title"),
            "pull_request_description": values.get("pull_request_description"),
            "diff": diff,
            "changed_files": changed_files if changed_files else None,
            "reference_comments": values.get("reference_comments"),
            "available_tests": values.get("available_tests"),
            "metadata": {
                "original_case": original_case,
                "recognized_fields": recognized,
            },
        }
