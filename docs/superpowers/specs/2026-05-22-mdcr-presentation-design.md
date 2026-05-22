# MDCR Course Presentation Design

## Purpose

Create an English academic presentation for the Week 13 course report on
Model-Driven Code Review Agent. The deck must remain within the course limit of
10 slides and support a spoken presentation under three minutes.

The presentation should foreground the software requirements analysis and
design perspective:

> The contribution is not a larger review prompt. It is an explicit
> model-driven review workflow that turns LLM code review into inspectable model
> transformations with validation and traceability.

## Audience And Success Criteria

The primary audience is the course instructor and classmates who have studied
model-driven methods. After three minutes, they should understand:

1. Why a pure-LLM one-shot review path is a weak process design for this topic.
2. Which explicit review models and transformations define the proposed method.
3. How the method is implemented with LangGraph, skills, schemas, and quality
   gates.
4. How the experiment compares the model-driven method with a pure-LLM baseline.
5. What the results support and what they do not yet prove.

The final deck should include speaker notes for every slide. Notes should form
one coherent English script with a target length of roughly 360 to 400 words.

## Recommended Deck Shape

Use an eight-slide academic deck. Eight slides leave enough room for method and
results while preserving a realistic three-minute pace.

| Slide | Working title | Main job | Time budget |
| --- | --- | --- | --- |
| 1 | Model-Driven Code Review Agent | State topic, research question, and central claim. | 10 s |
| 2 | Why Pure-LLM Review Is Not Enough | Motivate the problem with process opacity, weak testability, and weak traceability. | 20 s |
| 3 | Key Idea: Review as Model Transformations | Introduce the model-driven formulation and contrast it with one direct generation path. | 25 s |
| 4 | Semantic Review Models | Explain the canonical case, context, target-location, finding, and traceability models. | 30 s |
| 5 | LangGraph Workflow and Quality Gates | Show executable realization: nodes, local skills, schemas, validation, repair, self-check, export. | 30 s |
| 6 | Evaluation: Model-Driven vs Pure LLM | Explain controlled comparison on the filtered c-CRAB proxy set. | 20 s |
| 7 | Results: Better Grounding, Not Better Lexical Match | Present metrics and interpretation without overclaiming. | 30 s |
| 8 | Takeaways and Limitations | Close with contribution, limitations, and near-term research direction. | 20 s |

The nominal speaking time is about 165 seconds, leaving time for slide changes
and small pauses.

## Content Design

### Method Emphasis

Slides 3 to 5 are the center of the deck.

Slide 3 should use a compact two-path diagram:

- Pure LLM: Canonical case -> direct findings.
- Model-driven: Canonical case -> context -> target location -> finding ->
  quality gates -> export and traceability.

Slide 4 should make the semantic models legible as a designed system, not as a
list of JSON schemas. It should explain the roles of the models:

- Canonical Review Case Model stabilizes external benchmark input.
- Review Context Model captures what changed.
- Review Target Location Model decides where a review comment should attach.
- Review Finding Model decides what actionable issue should be said.
- Review Traceability Model links exported comments back to intermediate
  artifacts.

Slide 5 should show that the design is executable and testable:

- LangGraph nodes implement transformation boundaries.
- Local skills specify model transformations.
- JSON Schema, repair, and self-check reject weak or malformed artifacts.
- The harness persists prompts, parsed models, validation output, traces, and
  c-CRAB-compatible results.

### Result Emphasis

Slides 6 and 7 should separate experimental design from result interpretation.

Slide 6 should present the fairness controls:

- same filtered Stage 4 proxy set: 55 cases and 58 reference comments;
- same generation model and budget for both modes;
- same canonical input boundary and output adapter;
- comparison target: model-driven workflow versus pure-LLM baseline.

Slide 7 should use the final report metrics:

| Metric | Model-driven | Pure LLM |
| --- | --- | --- |
| BLEU | 0.0053 | 0.0074 |
| Location precision | 0.7500 | 0.6364 |
| Reference-location recall | 0.2586 | 0.2241 |

The interpretation should be explicit:

- Pure LLM is slightly closer in lexical wording.
- Model-driven review is better grounded at relevant review locations.
- The results support the design goal in a limited proxy-evaluation setting.

## Visual Direction

Use a restrained academic visual style:

- 16:9 layout with high information density but clear whitespace.
- English slide text only.
- Dark text on a light background with a small accent palette.
- Diagrams, metric bars, and concise labels instead of paragraph bullets.
- Reuse report concepts and numbers; do not invent unsupported evaluation
  results.

The deck should avoid marketing language, large decorative cover imagery, and
implementation screenshots that cannot be read during a three-minute talk.

## Evidence Sources

The slide content should be derived from existing repository artifacts:

- `README.md` for project scope and workflow summary.
- `docs/model_driven_review_method.md` for method framing.
- `report/mdcr_report/sections/04_method.tex` for model transformations.
- `report/mdcr_report/sections/09_experiments.tex` for experimental setup and
  final metrics.
- `report/mdcr_report/sections/13_conclusion.tex` for limitations and claims.

## Risks And Guardrails

- Do not claim that the first-version agent is a stronger code reviewer in
  absolute terms.
- Do not treat BLEU as the main code-review quality signal.
- Do not spend more than one slide on motivation.
- Do not let implementation details hide the course-facing MDE contribution.
- Keep every speaker note short enough for the slide time budget.

## Verification Plan

Before release:

1. Check that the deck has at most eight content slides and all text is English.
2. Check that each slide has speaker notes.
3. Sum the notes into a script and keep the delivery under three minutes.
4. Verify that all metrics match the report source.
5. Visually inspect the exported PPTX for readable diagrams, chart labels, and
   note presence.
