from pathlib import Path

from mdcr_agent.case_normalizer import load_jsonl_cases
from mdcr_agent.config_loader import build_generation_config
from mdcr_agent.harness import HarnessConfig, run_case, run_harness
from mdcr_agent.model_loader import load_json_schema
from mdcr_agent.retry import validate_with_schema
from mdcr_agent.traceability import build_traceability_model


ROOT = Path(__file__).resolve().parents[1]


def test_traceability_model_links_finding_to_exported_result():
    state = {
        "case_id": "case-1",
        "run_mode": "model-driven",
        "tool_name": "tool",
        "canonical_case": {
            "case_id": "case-1",
            "source_format": "ccrab",
            "task_type": "agent_review",
        },
        "review_target_location_model": {
            "targets": [
                {
                    "target_id": "T001",
                    "file": "src/foo.py",
                    "line": 2,
                    "category": "Robustness",
                    "suspected_concern": "Empty input is not handled.",
                    "rationale": "The changed line indexes items[0].",
                }
            ]
        },
        "review_findings": {
            "findings": [
                {
                    "finding_id": "F001",
                    "target_id": "T001",
                    "file": "src/foo.py",
                    "line": 2,
                    "category": "Robustness",
                    "problem": "Empty input is not handled.",
                    "evidence": "`items[0]` is indexed directly.",
                }
            ]
        },
        "validation_repair_result": {"passed": True, "errors": []},
        "self_check_result": {
            "passed": True,
            "accepted_findings": [{"finding_id": "F001"}],
            "rejected_findings": [],
            "errors": [],
        },
        "ccrab_tool_result": {
            "tools": {
                "tool": {
                    "findings": [
                        {
                            "file": "src/foo.py",
                            "line": 2,
                            "type": "Robustness",
                            "description": "Problem: Empty input is not handled.",
                        }
                    ]
                }
            }
        },
        "rendered_prompts": {"finding_prompt": "..."},
        "raw_outputs": {"finding": "..."},
        "warnings": [],
        "errors": [],
    }
    traceability = build_traceability_model(state)
    link = traceability["links"][0]
    assert link["target_id"] == "T001"
    assert link["finding_id"] == "F001"
    assert link["exported"] is True
    assert link["source_target"]["target_id"] == "T001"


def test_traceability_schema_validation():
    traceability = build_traceability_model(
        {
            "case_id": "case-1",
            "run_mode": "pure-llm",
            "canonical_case": {
                "case_id": "case-1",
                "source_format": "ccrab",
                "task_type": "agent_review",
            },
            "review_findings": {"findings": []},
            "ccrab_tool_result": {"tools": {"tool": {"findings": []}}},
            "warnings": [],
            "errors": [],
        }
    )
    schema = load_json_schema(ROOT / "models" / "traceability_schema.json")
    assert validate_with_schema(traceability, schema) == []


def test_graph_run_exposes_traceability_model():
    raw = load_jsonl_cases(ROOT / "benchmark" / "sample_ccrab_cases.jsonl")[0]
    profile, generation = build_generation_config(
        ROOT / "config", model_profile_name="mock", max_retries=2
    )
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
    assert state["traceability_model"]["links"]
    assert state["traceability_model"]["links"][0]["exported"] is True


def test_harness_persists_traceability_results(tmp_path):
    config = HarnessConfig(
        cases_path=ROOT / "benchmark" / "sample_ccrab_cases.jsonl",
        mode="model-driven",
        tool_name="model-driven",
        output_dir=tmp_path,
        model_profile_name="mock",
        force_mock=True,
        project_root=ROOT,
    )
    run_dir = run_harness(config)
    traceability_file = (
        run_dir / "traceability_results" / "sample-001_traceability.json"
    )
    assert traceability_file.exists()

