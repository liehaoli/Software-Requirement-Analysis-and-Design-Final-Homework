import json

from mdcr_agent.ccrab_sampler import sample_ccrab_cases
from mdcr_agent.harness import write_json
from mdcr_agent.lightweight_eval import (
    evaluate_case,
    evaluate_results,
    location_matches,
    sentence_bleu,
)


def _case(case_id="case-1"):
    return {
        "instance_id": case_id,
        "patch": "diff --git a/src/foo.py b/src/foo.py\n@@ -10 +10 @@\n+x\n",
        "reference_review_comments": [
            {
                "path": "src/foo.py",
                "original_line": 10,
                "text": "This should handle empty input before indexing the list.",
            }
        ],
    }


def _result(tool_name="tool"):
    return {
        "tools": {
            tool_name: {
                "success": True,
                "num_findings": 1,
                "findings": [
                    {
                        "file": "src/foo.py",
                        "line": 12,
                        "type": "Robustness",
                        "description": "Handle empty input before indexing the list.",
                    }
                ],
                "raw_output_file": None,
                "elapsed_seconds": 0.0,
                "error": None,
            }
        }
    }


def test_sentence_bleu_exact_match():
    assert sentence_bleu("handle empty input", ["handle empty input"]) == 1.0


def test_location_matches_with_tolerance():
    prediction = {"file": "src/foo.py", "line": 12}
    reference = {"file": "src/foo.py", "line": 10}
    assert location_matches(prediction, reference, line_tolerance=5)
    assert not location_matches(prediction, reference, line_tolerance=1)


def test_evaluate_case_reports_bleu_and_location_accuracy():
    report = evaluate_case(_case(), _result(), tool_name="tool", line_tolerance=5)
    assert report["num_predictions"] == 1
    assert report["num_reference_comments"] == 1
    assert report["location_accuracy"] == 1.0
    assert report["location_precision"] == 1.0
    assert report["reference_location_recall"] == 1.0
    assert report["bleu"] > 0


def test_reference_location_recall_deduplicates_prediction_matches():
    case = {
        "instance_id": "case-duplicate",
        "patch": "diff --git a/src/foo.py b/src/foo.py\n@@ -10 +10 @@\n+x\n",
        "reference_review_comments": [
            {
                "path": "src/foo.py",
                "original_line": 10,
                "text": "Handle empty input before indexing.",
            },
            {
                "path": "src/bar.py",
                "original_line": 30,
                "text": "Add a regression test for the alternate branch.",
            },
        ],
    }
    result = {
        "tools": {
            "tool": {
                "success": True,
                "num_findings": 2,
                "findings": [
                    {
                        "file": "src/foo.py",
                        "line": 10,
                        "type": "Robustness",
                        "description": "Handle empty input before indexing.",
                    },
                    {
                        "file": "src/foo.py",
                        "line": 12,
                        "type": "Robustness",
                        "description": "The same empty input issue appears here.",
                    },
                ],
                "raw_output_file": None,
                "elapsed_seconds": 0.0,
                "error": None,
            }
        }
    }

    report = evaluate_case(case, result, tool_name="tool", line_tolerance=5)

    assert report["location_precision"] == 1.0
    assert report["location_correct"] == 2
    assert report["reference_location_matched"] == 1
    assert report["reference_location_recall"] == 0.5


def test_extract_references_uses_ccrab_comment_aliases():
    report = evaluate_case(
        {
            "instance_id": "alias-case",
            "patch": "diff --git a/src/foo.py b/src/foo.py\n@@ -1 +1 @@\n+x\n",
            "comments": [
                {
                    "file": "src/foo.py",
                    "line": "12",
                    "body": "Handle empty input before indexing.",
                }
            ],
        },
        _result(),
        tool_name="tool",
        line_tolerance=5,
    )
    assert report["num_reference_comments"] == 1


def test_evaluate_results_loads_harness_layout(tmp_path):
    cases_path = tmp_path / "cases.jsonl"
    cases_path.write_text(json.dumps(_case(), ensure_ascii=False) + "\n", encoding="utf-8")
    result_path = tmp_path / "tool" / "case-1" / "result.json"
    write_json(result_path, _result("tool"))

    report_path = tmp_path / "report.json"
    report = evaluate_results(
        cases_path=cases_path,
        results_path=tmp_path / "tool",
        output_path=report_path,
        tool_name="tool",
    )
    assert report["number_of_evaluated_cases"] == 1
    assert report["location_accuracy"] == 1.0
    assert report["location_precision"] == 1.0
    assert report["case_location_accuracy"] == 1.0
    assert report["reference_location_recall"] == 1.0
    assert report["prediction_coverage"] == 1.0
    assert report_path.exists()


def test_sample_ccrab_cases_filters_reference_comments_and_diff_size(tmp_path):
    source = tmp_path / "source.jsonl"
    source.write_text(
        "\n".join(
            [
                json.dumps(_case("a"), ensure_ascii=False),
                json.dumps({"instance_id": "b", "patch": "diff"}, ensure_ascii=False),
                json.dumps(
                    {
                        **_case("c"),
                        "patch": "x" * 100,
                    },
                    ensure_ascii=False,
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    output = tmp_path / "sample.jsonl"
    sampled = sample_ccrab_cases(
        source_path=source,
        output_path=output,
        n=10,
        seed=42,
        max_diff_chars=80,
    )
    assert [case["instance_id"] for case in sampled] == ["a"]
    assert output.exists()
