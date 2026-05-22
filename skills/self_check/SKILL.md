---
name: self-check
description: Run an internal quality gate before exporting c-CRAB-compatible tool findings.
---

## Purpose

Reject weak, generic, ungrounded, or unexportable findings before result conversion. This self-check is not the benchmark evaluator. It is the agent's internal model-quality gate.

## Input Model

Review Finding Model.

## Transformation Rule

For each finding, evaluate:

1. Location: has `file` and either `line` or `hunk_header`.
2. Evidence: cites changed code, a hunk, or a concrete API/behavior in the diff.
3. Problem: states a specific risk or missing validation, not a generic complaint.
4. Fix: gives a concrete next action.
5. Test: when included, relates to the stated risk.
6. Category: exactly one allowed category.
7. Exportability: can be converted to c-CRAB `file`, `line`, `type`, and `description`.
8. Confidence: plausible for the amount of evidence.

Generic comment patterns to reject:

- "Looks good except improve this"
- "Please refactor"
- "This may be wrong" without evidence
- "Add tests" without naming behavior
- Style-only comments presented as correctness issues

## Output Model

Self-Check Model.

## Validation Rules

- Require file and line or hunk evidence.
- Require code-based evidence.
- Require a concrete suggested fix.
- Allow omitted `suggested_test` only when the finding is otherwise specific and the issue is not naturally testable.
- Reject generic comments or mark them low confidence.
- Prefer fewer high-quality findings over many weak findings.
- Use plain ASCII punctuation in self-check records.

## Failure Handling

After retry exhaustion:

- Keep accepted findings.
- Drop invalid findings.
- Record rejection reasons in `self_check_result`.
- Return empty findings if nothing passes the quality gate.
