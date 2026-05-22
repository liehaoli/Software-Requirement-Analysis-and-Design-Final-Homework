# Model-Driven Review Method Notes

This project treats code review as a chain of explicit software engineering models rather than as a single prompt. The design is informed by model-driven engineering, LLM prompting guidance, and code review practice.

## Research Inputs

- OMG Model Driven Architecture separates platform-independent models from platform-specific representations. The analogous split here is: c-CRAB raw data -> Canonical Review Case Model -> semantic review models -> c-CRAB-compatible result JSON.
- MDE literature emphasizes model transformations, validation, traceability, and model management tasks such as transformation, comparison, validation, and text generation.
- OpenAI guidance emphasizes clear instructions, concrete output formats, structured outputs, and evaluation-driven iteration.
- Anthropic guidance emphasizes exploring before acting, clear success criteria, prompt structure, verification, and repository-local guidance.
- Google code review guidance emphasizes design, functionality, complexity, tests, naming, comments, documentation, and maintaining code health.

## Method

The agent uses these model transformations:

```text
c-CRAB raw case
  -> Canonical Review Case Model
  -> Review Context Model
  -> Review Target Location Model
  -> Review Finding Model
  -> Validation / Repair
  -> Self-Check Model
  -> c-CRAB-compatible Tool Result
  -> Review Traceability Model
```

Each transformation has:

- an input model
- a transformation rule
- an output model
- validation rules
- failure handling

Skills are therefore not generic prompt tips. They are local transformation specifications for each model boundary.

## Skill Design Principles

1. Preserve traceability.
   Every downstream finding should be traceable to a case id, file, line or hunk, and code evidence.

2. Separate facts from inferences.
   PR title, description, diff, and changed files are facts. Review goals and behavioral concerns are inferences and should be phrased with appropriate confidence.

3. Prefer review value over volume.
   A few actionable findings are better than many generic comments.

4. Use closed schemas.
   Prompts and validators should reject extra fields, invalid categories, and ungrounded findings.

5. Treat repair as structural.
   Repair can normalize aliases and recover line numbers from hunks, but should not invent review content.

6. Keep evaluation honest.
   BLEU and location accuracy are lightweight proxy metrics. They are not official c-CRAB pass rate.

## Traceability Model

The Review Traceability Model is emitted after result conversion. It records:

- the transformation sequence and status
- warnings and errors per transformation
- each finding's `target_id`, `finding_id`, file, line, hunk, category, problem, and evidence
- whether the finding passed self-check
- whether it was exported to c-CRAB result JSON
- the prompt and raw-output artifact keys that produced it

This model is the architectural bridge between "LLM generated a comment" and "a model transformation pipeline produced an auditable review artifact." It is especially useful when comparing model-driven mode with pure-LLM mode.

## Architecture Improvement Backlog

- Add prompt/schema version identifiers to run manifests.
- Add per-skill unit tests with small input/output fixtures.
- Add provider-native structured output support when available.
- Add mutation/metamorphic checks, such as verifying that line-number-only changes do not alter semantic findings.
- Add a review taxonomy calibration set for category mapping.
- Add retrieval of local file context when running on cloned repositories, while keeping c-CRAB raw parsing isolated in the adapter.

## References

- OMG Model Driven Architecture: https://www.omg.org/mda/
- OMG MDA specifications overview: https://www.omg.org/mda/specs.htm
- Verification of model transformations survey: https://www.sciencedirect.com/science/article/pii/S1571066113000042
- Model-driven engineering traceability review: https://www.sciencedirect.com/science/article/pii/S0950584912001346
- OpenAI prompt engineering best practices: https://help.openai.com/en/articles/6654000-best-practices-for-prompt-engineering-with-openai-api
- OpenAI structured outputs: https://platform.openai.com/docs/guides/structured-outputs
- Anthropic Claude Code best practices: https://code.claude.com/docs/en/best-practices
- Anthropic success criteria guidance: https://docs.anthropic.com/en/docs/test-and-evaluate/define-success
- Google code review guide: https://google.github.io/eng-practices/review/
- Google "What to look for in a code review": https://google.github.io/eng-practices/review/reviewer/looking-for.html
