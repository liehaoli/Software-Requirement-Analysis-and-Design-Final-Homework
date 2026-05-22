from mdcr_agent.ccrab_output_adapter import convert_findings_to_ccrab_result


def test_ccrab_output_adapter_format():
    result = convert_findings_to_ccrab_result(
        {
            "findings": [
                {
                    "file": "src/foo.py",
                    "line": 42,
                    "category": "Robustness",
                    "problem": "Problem",
                    "evidence": "Evidence",
                    "suggested_fix": "Fix",
                    "suggested_test": "Test",
                }
            ]
        },
        "tool",
    )
    tool = result["tools"]["tool"]
    assert tool["success"] is True
    assert tool["num_findings"] == 1
    assert tool["findings"][0]["type"] == "Robustness"
    assert "Suggested fix" in tool["findings"][0]["description"]

