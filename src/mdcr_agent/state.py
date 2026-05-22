from __future__ import annotations

from typing import Any, NotRequired, TypedDict


class AgentState(TypedDict, total=False):
    raw_case: dict[str, Any]
    canonical_case: dict[str, Any]
    case_id: str
    pr_diff: str
    metadata: dict[str, Any]
    skills: dict[str, dict[str, Any]]
    review_context_model: dict[str, Any]
    review_target_location_model: dict[str, Any]
    review_findings: dict[str, Any]
    validation_repair_result: dict[str, Any]
    self_check_result: dict[str, Any]
    traceability_model: dict[str, Any]
    ccrab_tool_result: dict[str, Any]
    raw_outputs: dict[str, str]
    parsed_outputs: dict[str, Any]
    rendered_prompts: dict[str, str]
    errors: list[str]
    warnings: list[str]
    retry_count: int
    max_retries: int
    run_mode: str
    model_profile: dict[str, Any]
    generation_config: dict[str, Any]
    tool_name: str
    project_root: str
    llm_client: NotRequired[Any]
