import json
from pathlib import Path

from mdcr_agent.ccrab_quality_filter import (
    QualityFilterConfig,
    filter_ccrab_quality,
    judge_case_quality,
    parse_diff_hunks,
)
from mdcr_agent.llm_client import MockLLMClient


def _quality_case():
    return {
        "instance_id": "quality-case",
        "repo": "org/repo",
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
            },
            {
                "path": "src/foo.py",
                "line": 11,
                "body": "nit typo",
            },
            {
                "path": "src/foo.py",
                "body": "This has no usable line for location matching.",
            },
        ],
    }


def test_parse_diff_hunks_extracts_file_ranges():
    hunks = parse_diff_hunks(_quality_case()["patch"])
    assert hunks["src/foo.py"][0]["new_start"] == 10
    assert hunks["src/foo.py"][0]["new_end"] == 13


def test_quality_filter_keeps_actionable_location_grounded_comments():
    report, filtered = judge_case_quality(
        _quality_case(),
        QualityFilterConfig(min_text_tokens=5, line_tolerance=5),
    )
    assert report["keep"] is True
    assert report["num_comments"] == 3
    assert report["num_kept_comments"] == 1
    assert filtered is not None
    assert len(filtered["reference_review_comments"]) == 1


def test_quality_filter_writes_jsonl_and_report(tmp_path):
    source = tmp_path / "source.jsonl"
    source.write_text(json.dumps(_quality_case(), ensure_ascii=False) + "\n", encoding="utf-8")
    output = tmp_path / "filtered.jsonl"
    report_path = tmp_path / "report.json"

    summary = filter_ccrab_quality(
        source,
        output,
        report_path,
        QualityFilterConfig(min_text_tokens=5, line_tolerance=5),
    )

    assert summary["kept_cases"] == 1
    assert summary["kept_comments"] == 1
    assert output.exists()
    assert report_path.exists()


def test_hybrid_quality_filter_uses_mock_llm_without_real_api():
    report, filtered = judge_case_quality(
        _quality_case(),
        QualityFilterConfig(judge_mode="hybrid", min_text_tokens=5, line_tolerance=5),
        llm_client=MockLLMClient(),
        generation_config={},
        project_root=Path(__file__).resolve().parents[1],
    )
    assert report["num_kept_comments"] == 1
    assert filtered is not None


def test_author_thanks_does_not_make_actionable_thread_low_signal():
    case = _quality_case()
    case["reference_review_comments"] = [
        {
            "path": "src/foo.py",
            "line": 11,
            "body": (
                "@user1:\nThis should handle empty input before indexing the list "
                "because the new code can raise IndexError.\n\n"
                "@author:\nThanks, fixed in the next commit."
            ),
        }
    ]
    report, filtered = judge_case_quality(
        case,
        QualityFilterConfig(min_text_tokens=8, line_tolerance=5),
    )
    assert report["num_kept_comments"] == 1
    assert filtered is not None


def test_hybrid_mode_allows_llm_to_judge_short_technical_text():
    case = _quality_case()
    case["reference_review_comments"] = [
        {
            "path": "src/foo.py",
            "line": 11,
            "body": "Can raise ValueError.",
        }
    ]
    heuristic_report, _ = judge_case_quality(
        case,
        QualityFilterConfig(min_text_tokens=8, line_tolerance=5),
    )
    hybrid_report, filtered = judge_case_quality(
        case,
        QualityFilterConfig(judge_mode="hybrid", min_text_tokens=8, line_tolerance=5),
        llm_client=MockLLMClient(),
        generation_config={},
        project_root=Path(__file__).resolve().parents[1],
    )
    assert heuristic_report["num_kept_comments"] == 0
    assert hybrid_report["num_kept_comments"] == 1
    assert filtered is not None
