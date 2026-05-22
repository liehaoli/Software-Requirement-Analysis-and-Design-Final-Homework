import json
from pathlib import Path

from mdcr_agent.harness import write_json
from mdcr_agent.laura_judge_eval import (
    LauraJudgeConfig,
    judge_case_with_laura_rubric,
    judge_results_with_laura_rubric,
)
from mdcr_agent.llm_client import MockLLMClient


def _case(case_id="judge-case"):
    return {
        "instance_id": case_id,
        "repo": "org/repo",
        "pull_request": {
            "title": "Fix first item access",
            "body": "This changes item access behavior.",
        },
        "patch": (
            "diff --git a/src/foo.py b/src/foo.py\n"
            "@@ -10,3 +10,4 @@\n"
            " def first_item(items):\n"
            "+    return items[0]\n"
        ),
        "reference_review_comments": [
            {
                "path": "src/foo.py",
                "line": 11,
                "body": "This should handle empty input before indexing the list.",
            }
        ],
    }


def _result(tool_name="tool", findings=None):
    if findings is None:
        findings = [
            {
                "file": "src/foo.py",
                "line": 11,
                "type": "Robustness",
                "description": "Handle empty input before indexing the list.",
            }
        ]
    return {
        "tools": {
            tool_name: {
                "success": True,
                "num_findings": len(findings),
                "findings": findings,
                "raw_output_file": None,
                "elapsed_seconds": 0.0,
                "error": None,
            }
        }
    }


def test_laura_judge_scores_case_with_mock_llm():
    report = judge_case_with_laura_rubric(
        raw_case=_case(),
        result=_result(),
        tool_name="tool",
        llm_client=MockLLMClient(),
        generation_config={},
        project_root=Path(__file__).resolve().parents[1],
        config=LauraJudgeConfig(max_diff_chars=1000),
    )

    assert report["success"] is True
    assert report["scores"]["relevance"] == 5
    assert report["human_category"] == "Instrumental"
    assert report["i_score"] == 1
    assert report["ih_score"] == 1
    assert report["m_score"] == 0


def test_laura_judge_handles_empty_findings_with_mock_llm():
    report = judge_case_with_laura_rubric(
        raw_case=_case(),
        result=_result(findings=[]),
        tool_name="tool",
        llm_client=MockLLMClient(),
        generation_config={},
        project_root=Path(__file__).resolve().parents[1],
    )

    assert report["success"] is True
    assert report["human_category"] == "Misleading"
    assert report["m_score"] == 1
    assert report["num_predictions"] == 0


def test_laura_judge_batch_writes_report_and_continues_on_missing_result(tmp_path):
    cases_path = tmp_path / "cases.jsonl"
    cases_path.write_text(
        json.dumps(_case("case-a"), ensure_ascii=False)
        + "\n"
        + json.dumps(_case("case-b"), ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    result_path = tmp_path / "results" / "tool" / "case-a" / "result.json"
    write_json(result_path, _result("tool"))

    report_path = tmp_path / "judge.json"
    report = judge_results_with_laura_rubric(
        cases_path=cases_path,
        results_path=tmp_path / "results",
        output_path=report_path,
        tool_name="tool",
        llm_client=MockLLMClient(),
        generation_config={},
        project_root=Path(__file__).resolve().parents[1],
    )

    assert report["number_of_cases"] == 2
    assert report["number_of_evaluated_cases"] == 1
    assert report["number_of_judged_cases"] == 1
    assert report["missing_result_case_ids"] == ["case-b"]
    assert report["average_scores"]["operability"] == 5.0
    assert report_path.exists()
