---
name: review-suggestion-generation
description: Transform review targets into actionable, code-grounded review findings.
---

## Purpose

Generate structured review findings that a developer or downstream repair agent can act on. This transformation turns a target location into a review comment with a clear problem statement, code evidence, suggested fix, and optional suggested test.

## Input Model

Review Target Location Model plus Review Context Model and canonical diff.

Inputs to preserve:

- `target_id`
- `file`
- `line`
- `hunk_header`
- `category`
- `suspected_concern`
- `rationale`

## Transformation Rule

For each target:

1. Restate the concern as a concrete problem, not a vague warning.
2. Quote or paraphrase the exact changed code evidence. Include file and line or hunk.
3. Explain why the change matters in code-review terms: correctness, robustness, testing, compatibility, design, maintainability, security, documentation, efficiency, or error handling.
4. Suggest the smallest useful fix. Avoid speculative rewrites or broad refactors.
5. Suggest a test when the risk is behavioral and testable. If a test is not natural, omit `suggested_test` rather than inventing one.
6. Set confidence based on evidence:
   - high: diff alone strongly proves the issue
   - medium: likely issue, but whole-file context would help
   - low: plausible concern requiring confirmation

Review tone rule:

- Be direct, technical, and respectful.
- Avoid praise, filler, and generic "consider improving this" comments.
- Do not claim runtime failure unless the diff proves it.
- Do not use non-ASCII punctuation.

## Output Model

Review Finding Model.

Return only:

```json
{"findings":[{"finding_id":"F001","target_id":"T001","file":"path","line":1,"hunk_header":"@@ ... @@","category":"Robustness","severity":"medium","problem":"...","evidence":"...","suggested_fix":"...","suggested_test":"...","confidence":0.75}]}
```

## Validation Rules

- Findings require file, line or hunk evidence, category, problem, evidence, suggested fix, and confidence.
- Suggested fixes must be specific enough for an implementer to act on.
- Suggested tests must relate to the stated risk when a test is available or useful.
- Category must be one of the allowed categories exactly.
- Use `severity` values such as `low`, `medium`, or `high`.
- `confidence` must be a number from 0 to 1.
- Do not add fields outside the Review Finding Model.
- Do not include benchmark reference comments as evidence unless they are explicitly part of the allowed input for the experiment.

## Failure Handling

If a target is too weak or generic:

- Skip it rather than emitting a vague finding.
- If all targets are weak, return `{"findings":[]}`.
- Do not invent missing locations, tests, repository behavior, or owner intent.
