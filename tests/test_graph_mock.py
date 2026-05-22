from pathlib import Path

from mdcr_agent.case_normalizer import load_jsonl_cases
from mdcr_agent.config_loader import build_generation_config
from mdcr_agent.harness import HarnessConfig, run_case
from mdcr_agent.model_router import get_llm_client


ROOT = Path(__file__).resolve().parents[1]


def _profile_and_generation():
    return build_generation_config(ROOT / "config", model_profile_name="mock", max_retries=2)


def test_mock_model_routing_is_deterministic():
    profile, generation = _profile_and_generation()
    client = get_llm_client(profile, force_mock=True)
    first = client.generate("## Case Id\n\nx", "pure_review", generation).content
    second = client.generate("## Case Id\n\nx", "pure_review", generation).content
    assert first == second


def test_langgraph_mock_model_driven_run():
    raw = load_jsonl_cases(ROOT / "benchmark" / "sample_ccrab_cases.jsonl")[0]
    profile, generation = _profile_and_generation()
    config = HarnessConfig(
        cases_path=ROOT / "benchmark" / "sample_ccrab_cases.jsonl",
        mode="model-driven",
        tool_name="model-driven",
        output_dir=ROOT / "experiments" / "harness_runs",
        model_profile_name="mock",
        force_mock=True,
        project_root=ROOT,
    )
    state = run_case(raw, config, profile, generation)
    assert state["review_context_model"]["case_id"] == "sample-001"
    assert state["review_target_location_model"]["targets"]
    assert state["review_findings"]["findings"]
    assert state["ccrab_tool_result"]["tools"]["model-driven"]["num_findings"] == 1


def test_pure_llm_mock_run_is_separate():
    raw = load_jsonl_cases(ROOT / "benchmark" / "sample_ccrab_cases.jsonl")[0]
    profile, generation = _profile_and_generation()
    config = HarnessConfig(
        cases_path=ROOT / "benchmark" / "sample_ccrab_cases.jsonl",
        mode="pure-llm",
        tool_name="pure-llm",
        output_dir=ROOT / "experiments" / "harness_runs",
        model_profile_name="mock",
        force_mock=True,
        project_root=ROOT,
    )
    state = run_case(raw, config, profile, generation)
    assert "skills" not in state
    assert "review_context_model" not in state
    assert "review_target_location_model" not in state
    assert state["ccrab_tool_result"]["tools"]["pure-llm"]["num_findings"] == 1

