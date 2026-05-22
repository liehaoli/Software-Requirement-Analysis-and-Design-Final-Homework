import json
from pathlib import Path

from mdcr_agent.harness import HarnessConfig, run_harness


ROOT = Path(__file__).resolve().parents[1]


def test_harness_batch_run_saves_artifacts_and_manifest(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "SHOULD_NOT_APPEAR")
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
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["number_of_cases"] == 1
    assert manifest["mock_or_real"] == "mock"
    assert list((run_dir / "rendered_prompts").glob("*_review_context_prompt.md"))
    result = run_dir / "ccrab_tool_results" / "model-driven" / "sample-001" / "result.json"
    assert result.exists()
    all_text = "\n".join(path.read_text(encoding="utf-8") for path in run_dir.rglob("*") if path.is_file())
    assert "SHOULD_NOT_APPEAR" not in all_text


def test_harness_continues_after_one_failing_case(tmp_path):
    cases_path = tmp_path / "cases.jsonl"
    sample = (ROOT / "benchmark" / "sample_ccrab_cases.jsonl").read_text(encoding="utf-8").strip()
    cases_path.write_text(sample + "\n" + json.dumps({"case_id": "bad-case"}) + "\n", encoding="utf-8")
    config = HarnessConfig(
        cases_path=cases_path,
        mode="pure-llm",
        tool_name="pure-llm",
        output_dir=tmp_path / "runs",
        model_profile_name="mock",
        force_mock=True,
        project_root=ROOT,
    )
    run_dir = run_harness(config)
    assert (run_dir / "ccrab_tool_results" / "pure-llm" / "sample-001" / "result.json").exists()
    errors = (run_dir / "errors.jsonl").read_text(encoding="utf-8")
    assert "bad-case" in errors
