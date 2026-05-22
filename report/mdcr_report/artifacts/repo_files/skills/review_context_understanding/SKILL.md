---
name: review-context-understanding
description: Transform a canonical review case into a traceable review context model before any finding is generated.
---

## Purpose

Build a concise, source-grounded context model that separates benchmark input facts from inferred review intent. This skill is the platform-independent analysis step in the model-driven workflow: it turns raw PR information into a stable Review Context Model that later transformations can consume without reading c-CRAB fields directly.

The model should help a reviewer answer four questions:

- What changed in the diff?
- What user-visible, developer-visible, or system-level behavior might be affected?
- Which files and hunks deserve later inspection?
- What important context is unavailable and must not be invented?

## Input Model

Canonical Review Case Model:

- `case_id`
- `source_format`
- `task_type`
- `repository`
- `pull_request_title`
- `pull_request_description`
- `diff`
- `changed_files`
- `reference_comments`
- `available_tests`
- `metadata`

Treat `reference_comments` and `available_tests` as optional benchmark metadata. Do not use them to invent review findings unless the current experiment explicitly permits oracle access.

## Transformation Rule

Use a model-driven transformation:

1. Preserve identity and trace fields exactly: `case_id`, `source_format`, `task_type`, `repository`, PR title, and PR description.
2. Parse the diff into changed files and changed hunks. Prefer file paths and hunk headers from the diff over metadata when they disagree.
3. Summarize the change at the behavior level, not only the syntax level. Example: "removes an option from a selection call" is more useful than "one argument was deleted."
4. Infer `review_goal` only from visible PR title, description, issue text, commit message, and diff. Mark uncertainty as an assumption.
5. Identify unavailable context, such as whole-file implementation, test suite, runtime callers, framework semantics, or repository style guide.
6. Keep the output compact. Later nodes need a decision-ready model, not a duplicated diff.

Grounding rule:

- Every nontrivial inference must be traceable to the PR metadata or diff.
- Do not write conclusions like "this definitely breaks X" unless the diff proves it.
- Prefer "may affect", "appears to", or "needs confirmation" when context is partial.

## Output Model

Review Context Model.

Allowed fields only:

- `case_id`
- `source_format`
- `task_type`
- `repository`
- `pull_request_title`
- `pull_request_description`
- `review_goal`
- `changed_files`
- `changed_hunks_summary`
- `diff_summary`
- `assumptions`
- `unavailable_context`

## Validation Rules

- Preserve `case_id`, `source_format`, and `task_type`.
- Do not invent tests, reference comments, files, or repository details.
- Omit empty fields when rendering prompts.
- Do not add fields outside the Review Context Model.
- Do not include raw secrets, credentials, or environment variables.
- Use plain ASCII punctuation in model output to avoid downstream encoding issues.

## Failure Handling

If the diff cannot be summarized confidently:

- Keep required identity fields.
- Record uncertainty in `assumptions`.
- Record missing inputs in `unavailable_context`.
- Avoid producing review targets in this skill; target selection belongs to the next model transformation.
