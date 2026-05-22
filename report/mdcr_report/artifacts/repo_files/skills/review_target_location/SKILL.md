---
name: review-target-location
description: Transform review context into concrete, code-grounded review target locations.
---

## Purpose

Identify where a review comment should be placed. This is a model transformation from Review Context Model to Review Target Location Model, not generic bug localization. The target should represent a plausible human review comment anchor: a changed line, nearby unchanged context line, or hunk header that makes the concern actionable.

## Input Model

Review Context Model plus canonical diff.

Relevant inputs:

- `changed_files`
- `changed_hunks_summary`
- `diff_summary`
- `assumptions`
- canonical `diff`

## Transformation Rule

Use a two-pass review strategy:

1. Scan changed hunks for concrete risk signals:
   - removed guards, validation, permission checks, or error handling
   - changed API call options, defaults, or control-flow conditions
   - behavior changes without matching tests
   - compatibility-sensitive dependency or config changes
   - concurrency, async, security, serialization, or data migration changes
   - documentation/test gaps when behavior changes
2. Rank candidate locations by review value:
   - Prefer functional correctness, robustness, security, compatibility, and testing concerns over style.
   - Prefer small, specific, code-grounded targets over broad comments.
   - Skip purely subjective style remarks unless they affect maintainability.

Location rule:

- Prefer a changed `+` line when the concern is introduced by new code.
- Prefer the removed/changed hunk header when exact new-line mapping is ambiguous.
- If only a hunk is known, set `hunk_header` and choose the hunk's new start line as `line`.
- Do not target files not present in the diff.

Category mapping rule:

- Use only the allowed project categories.
- Map "nit", "style", or "cleanup" to `Maintainability` only when there is a real maintainability concern.
- Map missing/weak tests to `Testing`.
- Map edge cases, empty inputs, and invalid states to `Robustness` or `Error Handling`.
- Map broken behavior to `Functional Correctness`.
- Map API/version/config drift to `Compatibility`.
- Map unclear public behavior or changed usage to `Documentation`.

## Output Model

Review Target Location Model.

Return only:

```json
{"targets":[{"target_id":"T001","file":"path","line":1,"hunk_header":"@@ ... @@","category":"Robustness","suspected_concern":"...","rationale":"...","evidence_needed":"...","priority":"high"}]}
```

## Validation Rules

- Category must be one of the allowed review categories.
- Each target should include a file and either a line or hunk header.
- Rationale must be grounded in changed code.
- Do not emit generic targets such as "review the whole file."
- Do not emit a target without a concrete suspected concern.
- Do not add fields outside the Review Target Location Model.
- Use plain ASCII punctuation in model output.

## Failure Handling

If line numbers are ambiguous:

- Include `hunk_header`.
- Set `line` to the new-file start line from the hunk when possible.
- Explain the ambiguity in `rationale`.

If no actionable target exists, return `{"targets":[]}`.
