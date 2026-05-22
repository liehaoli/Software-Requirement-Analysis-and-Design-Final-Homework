from mdcr_agent.self_check import check_findings


def test_self_check_passes_valid_finding():
    result = check_findings(
        {
            "findings": [
                {
                    "file": "src/foo.py",
                    "line": 2,
                    "category": "Robustness",
                    "problem": "The function indexes the list without defining empty-list behavior.",
                    "evidence": "The changed line assigns `value = items[0]`, which raises IndexError.",
                    "suggested_fix": "Check for an empty list before indexing and return a documented default.",
                    "suggested_test": "Add a test for calling `first_item([])`.",
                    "confidence": 0.9,
                }
            ]
        }
    )
    assert result["passed"] is True
    assert len(result["accepted_findings"]) == 1


def test_self_check_rejects_weak_finding():
    result = check_findings(
        {
            "findings": [
                {
                    "file": "src/foo.py",
                    "category": "Robustness",
                    "problem": "fix this",
                    "evidence": "bad code",
                    "suggested_fix": "fix it",
                    "suggested_test": "test it",
                    "confidence": 0.1,
                }
            ]
        }
    )
    assert result["passed"] is False
    assert result["rejected_findings"]


def test_self_check_allows_missing_suggested_test_when_finding_is_specific():
    result = check_findings(
        {
            "findings": [
                {
                    "file": "src/foo.py",
                    "line": 2,
                    "category": "Maintainability",
                    "problem": "The changed call may alter scroll behavior without documenting the intended contract.",
                    "evidence": "The diff removes `from_scroll: true` from the `select_id` call.",
                    "suggested_fix": "Document why the option is unnecessary or restore it if the call relies on scroll-origin semantics.",
                    "confidence": 0.7,
                }
            ]
        }
    )
    assert result["passed"] is True
