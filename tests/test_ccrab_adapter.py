import pytest

from mdcr_agent.ccrab_adapter import CCRABAdapter, CCRABAdapterError
from mdcr_agent.case_normalizer import raw_case_diff, raw_reference_comments


def test_ccrab_adapter_aliases_and_metadata():
    raw = {
        "instance_id": "case-a",
        "repo": "org/repo",
        "pull_request": {"title": "Title", "body": "Body"},
        "patch": "diff --git a/src/foo.py b/src/foo.py\n@@ -1 +1 @@\n+x\n",
        "reference_review_comments": [{"body": "comment"}],
        "tests": [{"test_id": "T1"}],
        "extra_field": "preserved",
    }
    canonical = CCRABAdapter().normalize(raw)
    assert canonical["case_id"] == "case-a"
    assert canonical["repository"] == "org/repo"
    assert canonical["pull_request_title"] == "Title"
    assert canonical["reference_comments"] == [{"body": "comment"}]
    assert canonical["available_tests"] == [{"test_id": "T1"}]
    assert canonical["changed_files"] == ["src/foo.py"]
    assert canonical["metadata"]["original_case"]["extra_field"] == "preserved"


def test_ccrab_adapter_missing_case_id_gets_stable_hash():
    raw = {"diff": "diff --git a/a.py b/a.py\n@@ -1 +1 @@\n+x\n"}
    first = CCRABAdapter().normalize(raw)
    second = CCRABAdapter().normalize(raw)
    assert first["case_id"] == second["case_id"]
    assert first["case_id"].startswith("ccrab-")


def test_ccrab_adapter_missing_diff_error():
    with pytest.raises(CCRABAdapterError, match="diff/patch"):
        CCRABAdapter().normalize({"case_id": "bad"})


def test_ccrab_adapter_official_preprocessed_aliases():
    raw = {
        "instance_id": "repo-1",
        "repo": "org/repo",
        "pull_number": 123,
        "title": "PR title",
        "body": "PR body",
        "commit_to_review": {
            "patch_to_review": "diff --git a/pkg/a.py b/pkg/a.py\n@@ -1 +1 @@\n+x\n"
        },
        "metadata": {"difficulty": "medium"},
    }
    canonical = CCRABAdapter().normalize(raw)
    assert canonical["case_id"] == "repo-1"
    assert canonical["pull_request_id"] == 123
    assert canonical["diff"].startswith("diff --git")
    assert canonical["changed_files"] == ["pkg/a.py"]


def test_raw_case_helpers_share_adapter_aliases():
    raw = {
        "comments": [{"body": "comment"}],
        "commit_to_review": {
            "patch_to_review": "diff --git a/pkg/a.py b/pkg/a.py\n@@ -1 +1 @@\n+x\n"
        },
    }
    assert raw_reference_comments(raw) == [{"body": "comment"}]
    assert raw_case_diff(raw).startswith("diff --git")
