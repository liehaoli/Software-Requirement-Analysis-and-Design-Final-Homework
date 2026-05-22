# Review Target Location Model Transformation

Use the review target location skill to identify review comment target locations.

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
  "targets": [
    {
      "target_id": "T001",
      "file": "path",
      "line": 1,
      "hunk_header": "@@ ... @@",
      "category": "Robustness",
      "suspected_concern": "string",
      "rationale": "string",
      "evidence_needed": "string",
      "priority": "high"
    }
  ]
}
```

If there is no actionable target, return `{"targets":[]}`. Use ASCII punctuation only.

{{skills_sections}}

{{canonical_case_sections}}

## Review Context Model

{{review_context_model_json}}
