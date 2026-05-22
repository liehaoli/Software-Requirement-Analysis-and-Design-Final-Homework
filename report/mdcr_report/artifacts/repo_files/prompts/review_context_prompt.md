# Review Context Model Transformation

Use the review context understanding skill to transform the canonical case into a Review Context Model.

Return only JSON. The schema is closed: do not add fields outside this shape.

```json
{
  "case_id": "string",
  "source_format": "ccrab",
  "task_type": "agent_review",
  "repository": "string",
  "pull_request_title": "string",
  "pull_request_description": "string",
  "review_goal": "string",
  "changed_files": ["path"],
  "changed_hunks_summary": ["string"],
  "diff_summary": "string",
  "assumptions": ["string"],
  "unavailable_context": ["string"]
}
```

Omit optional fields when they are empty. Use ASCII punctuation only.

{{skills_sections}}

{{canonical_case_sections}}
