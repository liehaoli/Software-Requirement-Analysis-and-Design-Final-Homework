from mdcr_agent.output_parser import (
    extract_json_text,
    normalize_review_findings,
    parse_json_output,
)


def test_json_extraction_from_fenced_markdown():
    raw = 'Here:\n```json\n{"findings":[]}\n```\nDone'
    assert extract_json_text(raw) == '{"findings":[]}'
    parsed, errors = parse_json_output(raw)
    assert errors == []
    assert parsed == {"findings": []}


def test_invalid_json_parse_failure():
    parsed, errors = parse_json_output("```json\n{bad}\n```")
    assert parsed is None
    assert errors
    assert "Invalid JSON" in errors[0]


def test_safe_finding_aliases():
    normalized = normalize_review_findings(
        {"findings": [{"type": "Testing", "fix": "Add test", "test": "Run it"}]}
    )
    finding = normalized["findings"][0]
    assert finding["category"] == "Testing"
    assert finding["suggested_fix"] == "Add test"
    assert finding["suggested_test"] == "Run it"


def test_finding_line_and_hunk_are_extracted_from_evidence():
    normalized = normalize_review_findings(
        {
            "findings": [
                {
                    "finding_id": "F1",
                    "target_id": "T1",
                    "file": "web/src/message_edit.ts",
                    "category": "Maintainability",
                    "severity": "Low",
                    "problem": "The changed select_id call may alter scroll behavior.",
                    "evidence": "@@ -1272,7 +1272,7 @@\n+ select_id(msg.id, {then_scroll: true});",
                    "suggested_fix": "Document why the removed option is no longer needed.",
                    "confidence": 0.35,
                }
            ]
        }
    )
    finding = normalized["findings"][0]
    assert finding["hunk_header"] == "@@ -1272,7 +1272,7 @@"
    assert finding["line"] == 1272
