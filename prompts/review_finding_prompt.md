# Review Finding Model Transformation

Use the review suggestion generation skill to turn targets into actionable review findings.

Return only JSON. The schema is closed: do not add fields outside this shape.

Allowed categories:

- Functional Correctness
- Testing
- Robustness
- Compatibility
- Documentation
- Design
- Error Handling
- Maintainability
- Efficiency
- Security

```json
{
  "findings": [
    {
      "finding_id": "F001",
      "target_id": "T001",
      "file": "path",
      "line": 1,
      "hunk_header": "@@ ... @@",
      "category": "Robustness",
      "severity": "medium",
      "problem": "string",
      "evidence": "string",
      "suggested_fix": "string",
      "suggested_test": "string",
      "confidence": 0.75
    }
  ]
}
```

Every finding must include `file` and either `line` or `hunk_header`. Use ASCII punctuation only.

{{skills_sections}}

{{canonical_case_sections}}

## Review Context Model

{{review_context_model_json}}

## Review Target Location Model

{{review_target_location_model_json}}
