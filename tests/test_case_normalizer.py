from pathlib import Path

from mdcr_agent.case_normalizer import load_jsonl_cases, normalize_ccrab_case, select_raw_case
from mdcr_agent.model_loader import load_json_schema


ROOT = Path(__file__).resolve().parents[1]


def test_case_normalization_validates_schema():
    raw = load_jsonl_cases(ROOT / "benchmark" / "sample_ccrab_cases.jsonl")[0]
    schema = load_json_schema(ROOT / "models" / "review_case_schema.json")
    canonical = normalize_ccrab_case(raw, schema)
    assert canonical["case_id"] == "sample-001"
    assert canonical["source_format"] == "ccrab"
    assert canonical["task_type"] == "agent_review"


def test_select_raw_case_by_alias():
    cases = load_jsonl_cases(ROOT / "benchmark" / "sample_ccrab_cases.jsonl")
    assert select_raw_case(cases, "sample-001")["repo"] == "demo/repo"

