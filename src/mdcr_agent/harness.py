from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .case_normalizer import load_jsonl_cases, raw_case_id
from .config_loader import build_generation_config
from .graph import build_model_driven_graph, build_pure_llm_graph
from .model_router import get_llm_client
from .state import AgentState


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)


def write_json(path: str | Path, data: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_text(path: str | Path, data: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(data, encoding="utf-8")


@dataclass
class HarnessConfig:
    cases_path: Path
    mode: str
    tool_name: str
    output_dir: Path
    model_profile_name: str = "mock"
    model_override: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    max_retries: int = 2
    force_mock: bool = False
    project_root: Path = Path.cwd()


def build_initial_state(
    raw_case: dict[str, Any],
    config: HarnessConfig,
    model_profile: dict[str, Any],
    generation_config: dict[str, Any],
) -> AgentState:
    return {
        "raw_case": raw_case,
        "raw_outputs": {},
        "parsed_outputs": {},
        "rendered_prompts": {},
        "errors": [],
        "warnings": [],
        "retry_count": 0,
        "max_retries": config.max_retries,
        "run_mode": config.mode,
        "tool_name": config.tool_name,
        "model_profile": model_profile,
        "generation_config": generation_config,
        "project_root": str(config.project_root),
        "llm_client": get_llm_client(model_profile, config.force_mock),
    }


def run_case(
    raw_case: dict[str, Any],
    config: HarnessConfig,
    model_profile: dict[str, Any],
    generation_config: dict[str, Any],
) -> AgentState:
    state = build_initial_state(raw_case, config, model_profile, generation_config)
    graph = build_model_driven_graph() if config.mode == "model-driven" else build_pure_llm_graph()
    return graph.invoke(state)


def _artifact_dirs(run_dir: Path) -> dict[str, Path]:
    dirs = {
        "rendered_prompts": run_dir / "rendered_prompts",
        "raw_outputs": run_dir / "raw_outputs",
        "parsed_outputs": run_dir / "parsed_outputs",
        "validation_results": run_dir / "validation_results",
        "self_check_results": run_dir / "self_check_results",
        "traceability_results": run_dir / "traceability_results",
        "ccrab_tool_results": run_dir / "ccrab_tool_results",
    }
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


def persist_case_artifacts(
    state: AgentState,
    config: HarnessConfig,
    dirs: dict[str, Path],
) -> Path:
    case_id = state.get("case_id") or raw_case_id(state["raw_case"])
    case_safe = safe_name(case_id)
    tool_safe = safe_name(config.tool_name)

    for key, prompt in state.get("rendered_prompts", {}).items():
        write_text(dirs["rendered_prompts"] / f"{case_safe}_{key}.md", prompt)

    for key, raw_output in state.get("raw_outputs", {}).items():
        write_text(dirs["raw_outputs"] / f"{case_safe}_{key}.txt", raw_output)

    for key, parsed in state.get("parsed_outputs", {}).items():
        write_json(dirs["parsed_outputs"] / f"{case_safe}_{key}.json", parsed)

    write_json(
        dirs["validation_results"] / f"{case_safe}_validation.json",
        state.get("validation_repair_result", {}),
    )
    write_json(
        dirs["self_check_results"] / f"{case_safe}_self_check.json",
        state.get("self_check_result", {}),
    )
    write_json(
        dirs["traceability_results"] / f"{case_safe}_traceability.json",
        state.get("traceability_model", {}),
    )

    result_path = (
        dirs["ccrab_tool_results"]
        / tool_safe
        / case_safe
        / "result.json"
    )
    write_json(result_path, state.get("ccrab_tool_result", {}))
    return result_path


def run_harness(config: HarnessConfig) -> Path:
    cases = load_jsonl_cases(config.cases_path)
    model_profile, generation_config = build_generation_config(
        config.project_root / "config",
        model_profile_name=config.model_profile_name,
        model_override=config.model_override,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        max_retries=config.max_retries,
    )
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    run_dir = config.output_dir / run_id
    dirs = _artifact_dirs(run_dir)
    errors_path = run_dir / "errors.jsonl"
    errors_path.write_text("", encoding="utf-8")

    states: list[AgentState] = []
    prompt_files_used: set[str] = set()
    skill_files_used: set[str] = set()

    for index, raw_case in enumerate(cases):
        try:
            start = time.perf_counter()
            state = run_case(raw_case, config, model_profile, generation_config)
            elapsed = time.perf_counter() - start
            tool_entry = state.get("ccrab_tool_result", {}).get("tools", {}).get(
                config.tool_name
            )
            if tool_entry:
                tool_entry["elapsed_seconds"] = round(elapsed, 6)
            persist_case_artifacts(state, config, dirs)
            states.append(state)
            prompt_files_used.update(state.get("rendered_prompts", {}).keys())
            for skill in state.get("skills", {}).values():
                if skill.get("path"):
                    skill_files_used.add(skill["path"])
        except Exception as exc:  # keep batch running after case failures
            case_id = raw_case_id(raw_case) if isinstance(raw_case, dict) else f"case-{index}"
            with errors_path.open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps(
                        {
                            "case_id": case_id,
                            "error": str(exc),
                            "type": type(exc).__name__,
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    )
                    + "\n"
                )

    manifest = {
        "run_id": run_id,
        "timestamp": datetime.now(UTC).isoformat(),
        "mode": config.mode,
        "input_format": "ccrab",
        "output_format": "ccrab",
        "tool_name": config.tool_name,
        "model_profile": model_profile.get("name"),
        "provider": model_profile.get("provider"),
        "model": model_profile.get("model"),
        "temperature": generation_config.get("temperature"),
        "max_tokens": generation_config.get("max_tokens"),
        "max_retries": config.max_retries,
        "number_of_cases": len(cases),
        "mock_or_real": "mock" if config.force_mock or model_profile.get("provider") == "mock" else "real",
        "skill_files_used": sorted(skill_files_used),
        "prompt_files_used": sorted(prompt_files_used),
        "output_directories": {name: str(path) for name, path in dirs.items()},
    }
    write_json(run_dir / "manifest.json", manifest)
    return run_dir
