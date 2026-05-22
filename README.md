# Model-Driven Code Review Agent

This project implements a first-version LangGraph code review agent for c-CRAB-style benchmark cases. It treats review as a model-driven software engineering process: raw benchmark data is normalized into a Canonical Review Case Model, transformed through explicit semantic review models, validated, self-checked, and exported as c-CRAB-compatible tool results.

Code review is a good fit for model-driven software engineering because the task naturally moves through traceable abstractions: PR context, review target locations, structured findings, validation results, and export formats. This repository makes those abstractions first-class instead of hiding the process inside one large prompt.

## Current Scope

- Input: c-CRAB-style JSONL only.
- Output: c-CRAB-compatible `result.json` only.
- No Docker benchmark environment.
- No test generation.
- No full official c-CRAB evaluation pipeline.
- No web UI.

## Canonical Review Case Model

All input is first converted by `CCRABAdapter` into:

- `case_id`
- `source_format`
- `task_type`
- `repository`
- `pull_request_id`
- `pull_request_title`
- `pull_request_description`
- `diff`
- `changed_files`
- `reference_comments`
- `available_tests`
- `metadata`

Only `case_id`, `source_format`, `task_type`, `diff`, and `metadata` are required. Optional empty fields are omitted from prompts, so strings like `None` and empty lists are not sent to a model. Reference comments and generated tests are evaluation-only fields; they are retained in the canonical model for analysis but are not rendered into agent prompts.

## Semantic Review Models

The model-driven workflow uses three semantic models:

1. Review Context Model
2. Review Target Location Model
3. Review Finding Model

These make the review process inspectable and testable. The pure LLM baseline is separate: it uses the same canonical input, then asks directly for JSON review findings without loading skills or building intermediate semantic models.

The workflow also emits a Review Traceability Model after result conversion. It links each exported finding back to the case id, source target, finding id, file, line or hunk, validation status, self-check status, prompt keys, and raw-output keys.

## Validation, Repair, And Self-Check

Model output is parsed from raw text or Markdown code fences, normalized only through safe field aliases, validated with JSON Schema, and optionally repaired. The self-check gate rejects generic or unexportable findings before c-CRAB output conversion.

## LangGraph Workflow

Model-driven path:

```text
load_skills
normalize_ccrab_case
build_review_context_model
locate_review_targets
generate_review_findings
validate_and_repair
self_check_findings
convert_to_ccrab_tool_result
```

Pure LLM path:

```text
normalize_ccrab_case
pure_llm_review
convert_to_ccrab_tool_result
```

## Skills

Skills are local directories under `skills/`, each with YAML frontmatter and sections for purpose, input model, transformation rule, output model, validation rules, and failure handling. In this project, a skill is a model transformation specification. It defines how one review model is transformed into the next, which fields must be preserved, how traceability is maintained, and how invalid or weak outputs fail safely.

The design notes in `docs/model_driven_review_method.md` summarize the model-driven review method and research inputs used to shape the skills.

## Model Switching

Profiles live in `config/model_profiles.yaml`. Tests and examples use the deterministic `mock` profile. Real-compatible profiles read credentials only from environment variables and never persist key values.

## Harness

The harness loads JSONL cases, runs either mode, continues after per-case failures, and writes:

- rendered prompts
- raw outputs
- parsed outputs
- validation results
- self-check results
- traceability results
- c-CRAB-compatible result files
- `manifest.json`
- `errors.jsonl`

## Lightweight Evaluation

The official c-CRAB pass-rate evaluation requires Dockerized test execution and downstream agent resolution. For smaller course experiments, this repository also includes a proxy evaluator that reports:

- `bleu`: average best BLEU overlap between exported finding descriptions and `reference_review_comments`.
- `location_precision`: fraction of predicted findings whose `file` and `line` match a reference comment location within a configurable line tolerance.
- `reference_location_recall`: fraction of reference comments whose location is matched by at least one predicted finding, with duplicate prediction matches deduplicated.

These metrics are useful for quick comparisons, but they are not a replacement for official c-CRAB test-based pass rate.

Because BLEU and line-based accuracy require high-quality textual and location labels, the repository includes a proxy-evaluation quality filter. The official c-CRAB data already includes a quality funnel, but that funnel targets executable test generation and resolution rather than BLEU/location suitability. The local filter keeps comments with actionable text, usable file/line metadata, changed-file grounding, and line proximity to the diff hunk.

Filter the released Stage 4 data into a compact proxy-evaluation set:

```bash
python -m mdcr_agent.cli filter-ccrab-quality --source benchmark/ccrab_dataset/results_pipeline_funnel/stage4_agent_resolved.jsonl --output benchmark/ccrab_proxy_eval_filtered_stage4.jsonl --report experiments/eval_reports/ccrab_proxy_eval_filtered_stage4_report.json --judge-mode heuristic --min-score 0.75 --min-text-tokens 8 --line-tolerance 5 --max-diff-chars 6000
```

For a stronger semantic filter, run the same command with `--judge-mode hybrid` and a real model profile. The hybrid mode applies structural checks first, then asks an LLM judge whether each retained reference comment is fair for BLEU/location proxy evaluation. In the report experiment, this produced `benchmark/ccrab_proxy_eval_filtered_stage4_hybrid_claude-opus-4-7.jsonl` with 55 cases and 58 reference comments.

Alternatively, sample c-CRAB cases with reference comments:

```bash
python -m mdcr_agent.cli sample-ccrab --source benchmark/ccrab_dataset/results_preprocessed/preprocess_dataset.jsonl --output benchmark/ccrab_eval_sample_10.jsonl --n 10 --seed 42 --max-diff-chars 8000
```

Evaluate generated c-CRAB-compatible results:

```bash
python -m mdcr_agent.cli eval-lightweight --cases benchmark/ccrab_proxy_eval_filtered_stage4_hybrid_claude-opus-4-7.jsonl --results experiments/harness_runs/<run_id> --tool-name model-driven-gpt-5.5-filtered-stage4 --output experiments/eval_reports/model-driven_eval.json --line-tolerance 5
```

## LAURA-Style LLM-as-Judge Evaluation

The repository also includes an optional `judge-laura` command inspired by LAURA's evaluation setup. It scores generated review findings on five 1-5 dimensions:

- readability
- relevance
- brevity
- sufficiency
- operability

It also reports LAURA-style usefulness categories and derived `I-Score`, `IH-Score`, and `M-Score`: `Instrumental`, `Helpful`, `Uncertain`, and `Misleading`.

Example using a Claude-family judge through the OpenAI-compatible profile:

```bash
python -m mdcr_agent.cli judge-laura --cases benchmark/ccrab_proxy_eval_filtered_stage4_hybrid_claude-opus-4-7.jsonl --results experiments/harness_runs/merged_model-driven-gpt-5.5-filtered-stage4_20260515 --tool-name model-driven-gpt-5.5-filtered-stage4 --output experiments/eval_reports/model-driven-gpt-5.5-filtered-stage4_laura_judge_claude-opus-4-7.json --model-profile openai_compatible --model claude-opus-4-7 --temperature 0 --max-tokens 1024 --max-retries 1 --max-diff-chars 6000
```

This is an auxiliary proxy evaluation, not official c-CRAB pass rate.

## Setup

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

## CLI Usage

Single case model-driven mock:

```bash
python -m mdcr_agent.cli run --mode model-driven --case-id sample-001 --case-file benchmark/sample_ccrab_cases.jsonl --tool-name model-driven --output experiments/ccrab_tool_results/model-driven/sample-001/result.json --model-profile mock --mock
```

Single case pure LLM mock:

```bash
python -m mdcr_agent.cli run --mode pure-llm --case-id sample-001 --case-file benchmark/sample_ccrab_cases.jsonl --tool-name pure-llm --output experiments/ccrab_tool_results/pure-llm/sample-001/result.json --model-profile mock --mock
```

Batch model-driven mock:

```bash
python -m mdcr_agent.cli batch --cases benchmark/sample_ccrab_cases.jsonl --mode model-driven --tool-name model-driven --output-dir experiments/harness_runs --model-profile mock --mock --max-retries 2
```

Batch pure LLM mock:

```bash
python -m mdcr_agent.cli batch --cases benchmark/sample_ccrab_cases.jsonl --mode pure-llm --tool-name pure-llm --output-dir experiments/harness_runs --model-profile mock --mock --max-retries 2
```

## Tests And CI

Run:

```bash
pytest
```

GitHub Actions is configured in `.github/workflows/ci.yml` for Python 3.11.

## Limitations

This is a first-version research prototype. It exports compatible tool results but does not run c-CRAB's official Dockerized test evaluation, generate tests, or perform downstream coding-agent resolution.
