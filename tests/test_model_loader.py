from pathlib import Path

from mdcr_agent.model_loader import load_json_schema, load_model_schemas


ROOT = Path(__file__).resolve().parents[1]


def test_model_schema_loading():
    schema = load_json_schema(ROOT / "models" / "review_case_schema.json")
    assert schema["title"] == "Canonical Review Case Model"
    assert "case_id" in schema["required"]


def test_load_all_model_schemas():
    schemas = load_model_schemas(ROOT / "models")
    assert "review_case_schema" in schemas
    assert "review_finding_schema" in schemas

