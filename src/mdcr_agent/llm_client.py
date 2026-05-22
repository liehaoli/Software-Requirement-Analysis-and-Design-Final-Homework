from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

try:
    import requests
except ImportError:  # pragma: no cover - exercised only in minimal installs.
    requests = None  # type: ignore[assignment]


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str


class BaseLLMClient:
    provider = "base"
    model = "unknown"

    def generate(
        self,
        prompt: str,
        task: str,
        generation_config: dict[str, Any] | None = None,
    ) -> LLMResponse:
        raise NotImplementedError


def _json_response(obj: dict[str, Any]) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def _extract_case_id(prompt: str) -> str:
    match = re.search(r"## Case Id\s+([^\n]+)", prompt)
    return match.group(1).strip() if match else "sample-001"


def _extract_repo(prompt: str) -> str | None:
    match = re.search(r"## Repository\s+([^\n]+)", prompt)
    return match.group(1).strip() if match else None


def _extract_title(prompt: str) -> str | None:
    match = re.search(r"## Pull Request Title\s+([^\n]+)", prompt)
    return match.group(1).strip() if match else None


def _extract_file(prompt: str) -> str:
    match = re.search(r"^diff --git a/(.*?) b/(.*?)$", prompt, flags=re.MULTILINE)
    return match.group(2) if match else "src/foo.py"


def _extract_hunk(prompt: str) -> tuple[int, str | None]:
    match = re.search(r"^@@ .*?\+(\d+)(?:,\d+)? @@.*$", prompt, flags=re.MULTILINE)
    if not match:
        return 1, None
    line = int(match.group(1))
    return line + 1, match.group(0)


def _redact_credentials(text: str, api_key: str) -> str:
    redacted = text.replace(api_key, "[REDACTED_API_KEY]") if api_key else text
    return re.sub(r"sk-[A-Za-z0-9_*.-]{6,}", "[REDACTED_API_KEY]", redacted)


class MockLLMClient(BaseLLMClient):
    provider = "mock"
    model = "mock-reviewer"

    def __init__(self, model: str = "mock-reviewer"):
        self.model = model

    def generate(
        self,
        prompt: str,
        task: str,
        generation_config: dict[str, Any] | None = None,
    ) -> LLMResponse:
        case_id = _extract_case_id(prompt)
        file_path = _extract_file(prompt)
        line, hunk = _extract_hunk(prompt)
        repository = _extract_repo(prompt)
        title = _extract_title(prompt)

        if task == "review_context":
            obj = {
                "case_id": case_id,
                "source_format": "ccrab",
                "task_type": "agent_review",
                "repository": repository,
                "pull_request_title": title,
                "review_goal": "Identify actionable review comments for changed code.",
                "changed_files": [file_path],
                "changed_hunks_summary": [
                    "The change reads the first item through an intermediate value before returning it."
                ],
                "diff_summary": "The updated function still indexes items[0] directly.",
                "assumptions": [
                    "The review should focus on behavioral risks visible in the diff."
                ],
                "unavailable_context": [
                    "Full repository tests and runtime callers are not available."
                ],
            }
            return LLMResponse(_json_response(obj), self.provider, self.model)

        if task == "target_location":
            obj = {
                "targets": [
                    {
                        "target_id": "T001",
                        "file": file_path,
                        "line": line,
                        "hunk_header": hunk,
                        "category": "Robustness",
                        "suspected_concern": "The changed code still indexes the first item without guarding empty lists.",
                        "rationale": "The added line `value = items[0]` can raise IndexError when items is empty.",
                        "evidence_needed": "Behavior for empty input should be defined or tested.",
                        "priority": "high",
                    }
                ]
            }
            return LLMResponse(_json_response(obj), self.provider, self.model)

        if task in {"review_finding", "pure_review", "repair"}:
            obj = {
                "findings": [
                    {
                        "finding_id": "F001",
                        "target_id": None if task == "pure_review" else "T001",
                        "file": file_path,
                        "line": line,
                        "hunk_header": hunk,
                        "category": "Robustness",
                        "severity": "medium",
                        "problem": "The function still reads `items[0]` without handling an empty input list.",
                        "evidence": "The changed line assigns `value = items[0]`, which raises IndexError when `items` is empty.",
                        "suggested_fix": "Check whether `items` is empty before indexing and return an agreed default or raise a clearer exception.",
                        "suggested_test": "Add a test that calls `first_item([])` and asserts the intended empty-list behavior.",
                        "confidence": 0.92,
                    }
                ]
            }
            return LLMResponse(_json_response(obj), self.provider, self.model)

        if task == "quality_judge":
            comments: list[dict[str, Any]] = []
            match = re.search(
                r"## Reference Comments To Judge\s+```json\s*(.*?)```",
                prompt,
                flags=re.DOTALL | re.IGNORECASE,
            )
            if match:
                try:
                    parsed_comments = json.loads(match.group(1))
                    if isinstance(parsed_comments, list):
                        comments = [
                            item for item in parsed_comments if isinstance(item, dict)
                        ]
                except json.JSONDecodeError:
                    comments = []
            if not comments:
                comments = [
                    {"comment_index": int(index), "text": ""}
                    for index in re.findall(r'"comment_index"\s*:\s*(\d+)', prompt)
                ]
            judged: list[dict[str, Any]] = []
            for item in comments:
                index = int(item.get("comment_index", len(judged)))
                text = str(item.get("text", "")).lower()
                token_count = len(re.findall(r"[a-z0-9_]+", text))
                low_signal = bool(
                    re.search(r"\b(nit|typo|lgtm|looks good|thanks)\b", text)
                )
                keep = not (low_signal and token_count <= 4)
                judged.append(
                    {
                        "comment_index": index,
                        "keep": keep,
                        "score": 0.9 if keep else 0.2,
                        "reason": (
                            "Mock judge keeps actionable-looking comments."
                            if keep
                            else "Mock judge rejects short low-signal comments."
                        ),
                    }
                )
            obj = {
                "case_id": case_id,
                "comments": judged,
            }
            return LLMResponse(_json_response(obj), self.provider, self.model)

        if task == "laura_judge":
            candidates: list[dict[str, Any]] = []
            references: list[dict[str, Any]] = []
            candidate_match = re.search(
                r"## Candidate Findings To Evaluate\s+```json\s*(.*?)```",
                prompt,
                flags=re.DOTALL | re.IGNORECASE,
            )
            reference_match = re.search(
                r"## Reference Review Comments\s+```json\s*(.*?)```",
                prompt,
                flags=re.DOTALL | re.IGNORECASE,
            )
            if candidate_match:
                try:
                    parsed_candidates = json.loads(candidate_match.group(1))
                    if isinstance(parsed_candidates, list):
                        candidates = [
                            item for item in parsed_candidates if isinstance(item, dict)
                        ]
                except json.JSONDecodeError:
                    candidates = []
            if reference_match:
                try:
                    parsed_references = json.loads(reference_match.group(1))
                    if isinstance(parsed_references, list):
                        references = [
                            item for item in parsed_references if isinstance(item, dict)
                        ]
                except json.JSONDecodeError:
                    references = []

            candidate_text = " ".join(str(item.get("text", "")) for item in candidates).lower()
            reference_text = " ".join(str(item.get("text", "")) for item in references).lower()
            has_candidates = bool(candidates)
            semantic_match = bool(
                has_candidates
                and references
                and (
                    "empty" in candidate_text
                    and "empty" in reference_text
                    or "index" in candidate_text
                    and "index" in reference_text
                )
            )
            if not has_candidates:
                scores = {
                    "readability": 1,
                    "relevance": 1,
                    "brevity": 3,
                    "sufficiency": 1,
                    "operability": 1,
                }
                human_category = "Misleading"
                rationale = "Mock judge treats missing findings as not useful."
            elif semantic_match:
                scores = {
                    "readability": 4,
                    "relevance": 5,
                    "brevity": 4,
                    "sufficiency": 4,
                    "operability": 5,
                }
                human_category = "Instrumental"
                rationale = "Mock judge found a candidate aligned with the reference concern."
            else:
                scores = {
                    "readability": 4,
                    "relevance": 3,
                    "brevity": 4,
                    "sufficiency": 3,
                    "operability": 3,
                }
                human_category = "Helpful"
                rationale = "Mock judge found a plausible but not clearly matching review."
            obj = {
                "case_id": case_id,
                "scores": scores,
                "human_category": human_category,
                "i_score": 1 if human_category == "Instrumental" else 0,
                "ih_score": 1 if human_category in {"Instrumental", "Helpful"} else 0,
                "m_score": 1 if human_category == "Misleading" else 0,
                "rationale": rationale,
                "finding_assessments": [
                    {
                        "finding_index": index,
                        "category": human_category,
                        "reason": rationale,
                    }
                    for index, _ in enumerate(candidates)
                ],
            }
            return LLMResponse(_json_response(obj), self.provider, self.model)

        return LLMResponse("{}", self.provider, self.model)


class OpenAICompatibleLLMClient(BaseLLMClient):
    def __init__(self, profile: dict[str, Any]):
        self.profile = profile
        self.provider = profile.get("provider", "openai_compatible")
        self.model = profile.get("model", "unknown")

    def generate(
        self,
        prompt: str,
        task: str,
        generation_config: dict[str, Any] | None = None,
    ) -> LLMResponse:
        base_url = os.environ.get(self.profile.get("base_url_env", ""), "").rstrip("/")
        if not base_url and self.provider == "openai_compatible":
            base_url = "https://api.openai.com/v1"
        api_key = os.environ.get(self.profile.get("api_key_env", ""), "")
        if not base_url or not api_key:
            raise RuntimeError(
                f"Missing environment configuration for provider {self.provider}"
            )

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Return only valid JSON for the requested code review model.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": (generation_config or {}).get("temperature", 0),
            "max_tokens": (generation_config or {}).get("max_tokens", 2048),
        }
        endpoint = f"{base_url}/chat/completions"
        timeout = (generation_config or {}).get("timeout_seconds", 120)

        if requests is not None:
            try:
                response = requests.post(
                    endpoint,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                    timeout=timeout,
                )
                response.raise_for_status()
                data = response.json()
            except Exception as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                body = getattr(getattr(exc, "response", None), "text", "")
                body = _redact_credentials(body, api_key)[:800] if body else ""
                details = f" status={status}" if status is not None else ""
                if body:
                    details = f"{details} body={body}"
                raise RuntimeError(
                    f"LLM request failed for provider {self.provider}{details}"
                ) from exc
            content = data["choices"][0]["message"]["content"]
            return LLMResponse(content, self.provider, self.model)

        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=timeout,
            ) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed for provider {self.provider}") from exc

        content = data["choices"][0]["message"]["content"]
        return LLMResponse(content, self.provider, self.model)
