from __future__ import annotations

from pathlib import Path
from typing import Any

from .case_normalizer import normalize_ccrab_case
from .ccrab_output_adapter import convert_findings_to_ccrab_result
from .model_loader import load_json_schema
from .output_parser import normalize_review_findings, parse_json_output
from .prompt_manager import PromptManager
from .retry import should_retry, validate_with_schema
from .self_check import check_findings
from .skill_loader import load_skills
from .state import AgentState
from .traceability import build_traceability_model


def _root(state: AgentState) -> Path:
    return Path(state.get("project_root") or Path.cwd())


def _schema(state: AgentState, filename: str) -> dict[str, Any]:
    return load_json_schema(_root(state) / "models" / filename)


def _prompt_manager(state: AgentState) -> PromptManager:
    return PromptManager(_root(state) / "prompts")


def _append_error(state: AgentState, message: str) -> None:
    state.setdefault("errors", []).append(message)


def _append_warning(state: AgentState, message: str) -> None:
    state.setdefault("warnings", []).append(message)


def _store_prompt(state: AgentState, key: str, prompt: str) -> None:
    state.setdefault("rendered_prompts", {})[key] = prompt


def _store_raw(state: AgentState, key: str, raw_output: str) -> None:
    state.setdefault("raw_outputs", {})[key] = raw_output


def _store_parsed(state: AgentState, key: str, parsed: Any) -> None:
    state.setdefault("parsed_outputs", {})[key] = parsed


def load_skills_node(state: AgentState) -> AgentState:
    state["skills"] = load_skills(_root(state) / "skills")
    return state


def normalize_ccrab_case_node(state: AgentState) -> AgentState:
    canonical = normalize_ccrab_case(
        state["raw_case"], _schema(state, "review_case_schema.json")
    )
    state["canonical_case"] = canonical
    state["case_id"] = canonical["case_id"]
    state["pr_diff"] = canonical["diff"]
    state["metadata"] = canonical["metadata"]
    return state


def build_review_context_model_node(state: AgentState) -> AgentState:
    prompt = _prompt_manager(state).render(
        "review_context_prompt.md",
        {
            "canonical_case": state["canonical_case"],
            "skills": {
                "review_context_understanding": state.get("skills", {}).get(
                    "review_context_understanding"
                )
            },
        },
    )
    _store_prompt(state, "review_context_prompt", prompt)
    response = state["llm_client"].generate(
        prompt, "review_context", state.get("generation_config", {})
    )
    _store_raw(state, "review_context", response.content)
    parsed, errors = parse_json_output(response.content)
    if errors or parsed is None:
        _append_error(state, "review_context parse failed: " + "; ".join(errors))
        parsed = {}
    validation_errors = validate_with_schema(parsed, _schema(state, "review_context_schema.json"))
    if validation_errors:
        _append_warning(
            state,
            "review_context schema failed: " + "; ".join(validation_errors),
        )
    state["review_context_model"] = parsed
    _store_parsed(state, "review_context", parsed)
    return state


def locate_review_targets_node(state: AgentState) -> AgentState:
    prompt = _prompt_manager(state).render(
        "review_target_location_prompt.md",
        {
            "canonical_case": state["canonical_case"],
            "skills": {
                "review_target_location": state.get("skills", {}).get(
                    "review_target_location"
                )
            },
            "review_context_model": state.get("review_context_model", {}),
        },
    )
    _store_prompt(state, "target_location_prompt", prompt)
    response = state["llm_client"].generate(
        prompt, "target_location", state.get("generation_config", {})
    )
    _store_raw(state, "target_location", response.content)
    parsed, errors = parse_json_output(response.content)
    if errors or parsed is None:
        _append_error(state, "target_location parse failed: " + "; ".join(errors))
        parsed = {"targets": []}
    validation_errors = validate_with_schema(
        parsed, _schema(state, "review_target_location_schema.json")
    )
    if validation_errors:
        _append_warning(
            state,
            "target_location schema failed: " + "; ".join(validation_errors),
        )
    state["review_target_location_model"] = parsed
    _store_parsed(state, "target_location", parsed)
    return state


def generate_review_findings_node(state: AgentState) -> AgentState:
    prompt = _prompt_manager(state).render(
        "review_finding_prompt.md",
        {
            "canonical_case": state["canonical_case"],
            "skills": {
                "review_suggestion_generation": state.get("skills", {}).get(
                    "review_suggestion_generation"
                )
            },
            "review_context_model": state.get("review_context_model", {}),
            "review_target_location_model": state.get("review_target_location_model", {}),
        },
    )
    _store_prompt(state, "finding_prompt", prompt)
    response = state["llm_client"].generate(
        prompt, "review_finding", state.get("generation_config", {})
    )
    _store_raw(state, "finding", response.content)
    parsed, errors = parse_json_output(response.content)
    if errors or parsed is None:
        _append_error(state, "finding parse failed: " + "; ".join(errors))
        parsed = {"findings": []}
    findings = normalize_review_findings(parsed)
    state["review_findings"] = findings
    _store_parsed(state, "finding", findings)
    return state


def validate_and_repair_node(state: AgentState) -> AgentState:
    schema = _schema(state, "review_finding_schema.json")
    findings = state.get("review_findings", {"findings": []})
    errors = validate_with_schema(findings, schema)
    attempts = 0
    raw_output = state.get("raw_outputs", {}).get("finding", "")

    while should_retry(errors, attempts, state.get("max_retries", 2)):
        attempts += 1
        state["retry_count"] = attempts
        prompt = _prompt_manager(state).render(
            "repair_prompt.md",
            {
                "schema_name": "review_finding_schema",
                "validation_errors": errors,
                "raw_output": raw_output,
            },
        )
        _store_prompt(state, "repair_prompt", prompt)
        response = state["llm_client"].generate(
            prompt, "repair", state.get("generation_config", {})
        )
        raw_output = response.content
        _store_raw(state, f"repair_{attempts}", raw_output)
        parsed, parse_errors = parse_json_output(raw_output)
        if parse_errors or parsed is None:
            errors = parse_errors
            continue
        findings = normalize_review_findings(parsed)
        errors = validate_with_schema(findings, schema)

    if errors:
        _append_error(state, "review_finding validation failed: " + "; ".join(errors))
        findings = {"findings": []}

    state["review_findings"] = findings
    state["validation_repair_result"] = {
        "passed": not errors,
        "errors": errors,
        "attempts": attempts,
    }
    _store_parsed(state, "validated_findings", findings)
    return state


def self_check_findings_node(state: AgentState) -> AgentState:
    prompt = _prompt_manager(state).render(
        "self_check_prompt.md",
        {"review_findings": state.get("review_findings", {"findings": []})},
    )
    _store_prompt(state, "self_check_prompt", prompt)
    result = check_findings(state.get("review_findings", {"findings": []}))

    attempts = state.get("retry_count", 0)
    while not result["passed"] and should_retry(
        result["errors"], attempts, state.get("max_retries", 2)
    ):
        attempts += 1
        state["retry_count"] = attempts
        repair_prompt = _prompt_manager(state).render(
            "repair_prompt.md",
            {
                "schema_name": "self_check_review_findings",
                "validation_errors": result["errors"],
                "raw_output": state.get("raw_outputs", {}).get("finding", ""),
            },
        )
        _store_prompt(state, "repair_prompt", repair_prompt)
        response = state["llm_client"].generate(
            repair_prompt, "repair", state.get("generation_config", {})
        )
        _store_raw(state, f"self_check_repair_{attempts}", response.content)
        parsed, parse_errors = parse_json_output(response.content)
        if parse_errors or parsed is None:
            result = {
                "passed": False,
                "accepted_findings": [],
                "rejected_findings": [],
                "errors": parse_errors,
            }
            continue
        state["review_findings"] = normalize_review_findings(parsed)
        result = check_findings(state["review_findings"])

    if not result["passed"]:
        state["review_findings"] = {"findings": result["accepted_findings"]}
    state["self_check_result"] = result
    return state


def convert_to_ccrab_tool_result_node(state: AgentState) -> AgentState:
    accepted = state.get("self_check_result", {}).get("accepted_findings")
    findings = (
        {"findings": accepted}
        if isinstance(accepted, list)
        else state.get("review_findings", {"findings": []})
    )
    state["ccrab_tool_result"] = convert_findings_to_ccrab_result(
        findings,
        state.get("tool_name", state.get("run_mode", "model-driven")),
        error=None if not state.get("errors") else "; ".join(state["errors"]),
    )
    return state


def build_traceability_model_node(state: AgentState) -> AgentState:
    traceability_model = build_traceability_model(state)
    validation_errors = validate_with_schema(
        traceability_model, _schema(state, "traceability_schema.json")
    )
    if validation_errors:
        _append_warning(
            state,
            "traceability schema failed: " + "; ".join(validation_errors),
        )
        traceability_model["warnings"] = state.get("warnings", [])
    state["traceability_model"] = traceability_model
    _store_parsed(state, "traceability", traceability_model)
    return state


def pure_llm_review_node(state: AgentState) -> AgentState:
    prompt = _prompt_manager(state).render(
        "pure_llm_baseline_prompt.md",
        {"canonical_case": state["canonical_case"]},
    )
    _store_prompt(state, "pure_llm_prompt", prompt)
    response = state["llm_client"].generate(
        prompt, "pure_review", state.get("generation_config", {})
    )
    _store_raw(state, "pure_llm", response.content)
    parsed, errors = parse_json_output(response.content)
    if errors or parsed is None:
        _append_error(state, "pure_llm parse failed: " + "; ".join(errors))
        parsed = {"findings": []}
    findings = normalize_review_findings(parsed)
    validation_errors = validate_with_schema(
        findings, _schema(state, "review_finding_schema.json")
    )
    if validation_errors:
        _append_error(
            state,
            "pure_llm review_finding schema failed: " + "; ".join(validation_errors),
        )
        findings = {"findings": []}
    state["review_findings"] = findings
    state["self_check_result"] = check_findings(findings)
    accepted = state["self_check_result"]["accepted_findings"]
    state["review_findings"] = {"findings": accepted}
    _store_parsed(state, "pure_llm", state["review_findings"])
    return state
