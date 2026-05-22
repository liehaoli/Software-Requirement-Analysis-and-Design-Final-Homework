from pathlib import Path

from mdcr_agent.model_loader import load_json_schema
from mdcr_agent.retry import build_repair_prompt, should_retry, validate_with_schema


ROOT = Path(__file__).resolve().parents[1]


def test_schema_validation_success_and_failure():
    schema = load_json_schema(ROOT / "models" / "review_finding_schema.json")
    valid = {
        "findings": [
            {
                "finding_id": "F1",
                "target_id": "T1",
                "file": "a.py",
                "line": 1,
                "category": "Robustness",
                "severity": "medium",
                "problem": "Indexes without checking empty input.",
                "evidence": "`items[0]` is used.",
                "suggested_fix": "Guard empty input before indexing.",
                "suggested_test": "Test empty input.",
                "confidence": 0.8,
            }
        ]
    }
    assert validate_with_schema(valid, schema) == []
    errors = validate_with_schema({"findings": [{"file": "a.py"}]}, schema)
    assert errors


def test_retry_decision_and_repair_prompt():
    assert should_retry(["bad"], 0, 2) is True
    assert should_retry(["bad"], 2, 2) is False
    prompt = build_repair_prompt("schema", ["x missing"], '{"x": null}')
    assert "x missing" in prompt
    assert "schema" in prompt

