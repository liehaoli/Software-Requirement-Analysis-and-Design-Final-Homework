---
name: validation-and-repair
description: Validate semantic model outputs and repair structure without inventing review content.
---

## Purpose

Ensure every semantic model is parseable, schema-valid, traceable, and safe to export. This is a quality gate in the model-driven pipeline: models are first-class artifacts, so invalid transformations must be repaired or explicitly failed.

## Input Model

Raw model output, parsed JSON, schema errors, previous semantic models, and the target JSON schema name.

## Transformation Rule

Repair in this order:

1. Extract JSON from text or code fences.
2. Normalize safe aliases only:
   - `type` -> `category`
   - `fix` -> `suggested_fix`
   - `test` -> `suggested_test`
3. Remove fields not allowed by the target schema.
4. Map invalid categories only when the mapping is semantically obvious:
   - `nit`, `style`, `cleanup` -> `Maintainability`
   - `test`, `tests`, `coverage` -> `Testing`
   - `bug`, `correctness` -> `Functional Correctness`
5. Recover line or hunk location from evidence only when the evidence contains a diff hunk header.
6. Preserve original problem, evidence, target, and confidence whenever possible.

Do not perform semantic invention during repair. If required evidence is absent, fail safely.

## Output Model

Schema-valid Review Finding Model or an empty findings list with explicit errors.

## Validation Rules

- Do not invent findings.
- Do not repeat the full diff in repair prompts unless required.
- Preserve original evidence and target references where possible.
- Prefer deleting ungrounded findings over making them look valid.
- Keep repair prompts short and focused on schema errors.
- Use plain ASCII punctuation in repaired JSON.

## Failure Handling

After retry exhaustion:

- Return `{"findings":[]}` for Review Finding Model failures.
- Record validation errors.
- Keep raw outputs and parsed outputs for auditability.
