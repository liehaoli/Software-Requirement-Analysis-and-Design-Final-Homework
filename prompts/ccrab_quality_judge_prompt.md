# c-CRAB Proxy-Evaluation Quality Judge

Judge whether each reference review comment is suitable as a gold label for lightweight proxy evaluation of a code review agent.

The proxy metrics are:

- BLEU against the human review comment text.
- Location accuracy using file and line.

A comment should be kept only if it is actionable, technically grounded in the diff, and has enough location information for file/line evaluation. Do not judge whether the agent will find it; judge whether it is a fair evaluation target.

Return only JSON in this shape:

```json
{
  "case_id": "string",
  "comments": [
    {
      "comment_index": 0,
      "keep": true,
      "score": 0.0,
      "reason": "string"
    }
  ]
}
```

Use these criteria:

- Keep comments that identify a concrete, technically verifiable issue or improvement.
- Keep comments whose file and line are usable for location matching.
- Drop comments that are purely stylistic, subjective, conversational, too short to evaluate, or not grounded in the diff.
- Drop comments whose location cannot be mapped to the changed file/hunk.

## Case Id

{{case_id}}

## Canonical Case

{{canonical_case_sections}}

## Reference Comments To Judge

```json
{{reference_comments_json}}
```
