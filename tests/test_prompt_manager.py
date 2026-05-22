from pathlib import Path

from mdcr_agent.prompt_manager import PromptManager, filter_empty_fields


ROOT = Path(__file__).resolve().parents[1]


def test_filter_empty_fields_recursively():
    assert filter_empty_fields(
        {"a": None, "b": "", "c": [], "d": {}, "e": "x", "f": {"g": None, "h": 1}}
    ) == {"e": "x", "f": {"h": 1}}


def test_empty_fields_omitted_from_rendered_prompt():
    canonical = {
        "case_id": "sample-001",
        "source_format": "ccrab",
        "task_type": "agent_review",
        "repository": None,
        "pull_request_description": None,
        "diff": "diff --git a/a.py b/a.py\n@@ -1 +1 @@\n+x\n",
        "changed_files": [],
        "reference_comments": [{"body": "ground truth must not be rendered"}],
        "available_tests": [{"test_id": "gold-test"}],
        "metadata": {"original_case": {"secret": "not rendered"}},
    }
    prompt = PromptManager(ROOT / "prompts").render(
        "pure_llm_baseline_prompt.md", {"canonical_case": canonical}
    )
    assert "sample-001" in prompt
    assert "Pull Request Description" not in prompt
    assert "Repository" not in prompt
    assert "[]" not in prompt
    assert "None" not in prompt
    assert "secret" not in prompt
    assert "ground truth" not in prompt
    assert "gold-test" not in prompt
