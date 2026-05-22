# c-CRAB Notes

## 1. What c-CRAB is

c-CRAB, introduced in the paper *Code Review Agent Benchmark* (arXiv:2603.23448), is a PR-level benchmark for evaluating code review agents. Its central idea is to test whether an agent can produce review comments that help a downstream coding agent resolve issues that human reviewers identified.

The benchmark is not a generic diff-comment dataset. Human review comments are converted into executable tests, and an evaluated tool's review finding is useful only when the downstream resolution process can use it to produce a patch that passes the corresponding generated tests.

## 2. Relevant c-CRAB Repository Files

The public repository at `https://github.com/c-CRAB-Benchmark/dataset` is relevant for this project in these areas:

- `README.md`: release overview and instructions.
- `results_preprocessed/preprocess_dataset.jsonl`: released preprocessed benchmark input cases.
- `results_pipeline_funnel/stage0_*` through `stage4_*`: intermediate funnel artifacts for converting human review comments into benchmark-ready tests.
- `run_tool_eval.py`: single-tool evaluation runner.
- `run_batch_tool_eval.py`: batch evaluation runner.
- `raw_results_compressed/`: compressed released outputs from evaluated systems.

## 3. Released Benchmark Input File

The released benchmark input appears to be `results_preprocessed/preprocess_dataset.jsonl`. The repository also includes pipeline-stage files that explain how examples move from raw review comments through filtering, generated tests, validation, and benchmark release.

This implementation does not assume one fixed JSON schema for every stage file. It accepts c-CRAB-style cases through a defensive adapter.

The local release summary reports this quality funnel:

- Stage 0: full SWE-CARE test split.
- Stage 1: LLM-based comment quality filter.
- Stage 2: Docker image availability.
- Stage 3: generated fail-to-pass tests verified.
- Stage 4: comments resolved by a downstream agent.

For this course project's BLEU and location proxy metrics, Stage 4 is a better starting point than the broader preprocessed file, but it is still not sufficient by itself: some retained comments lack line metadata or have diffs too large for controlled LLM experiments. The project therefore adds a separate proxy-evaluation filter that checks actionable text, usable file/line labels, changed-file grounding, and line proximity to a changed hunk. On the local release, the heuristic filter produced 63 cases and 66 comments from Stage 4 with `max_diff_chars=6000`.

## 4. Fields Available or Variable in c-CRAB-Style Cases

c-CRAB-style data can expose fields such as:

- case identity: `case_id`, `instance_id`, `id`
- repository: `repository`, `repo`, `repo_name`
- PR metadata: `pull_request_id`, `pr_id`, `number`, `pull_request.title`, `pull_request.body`, `title`, `body`
- diff: `diff`, `patch`, `pr_diff`, `pull_request_diff`
- human/reference review comments: `reference_review_comments`, `reference_comments`, `review_comments`, `comments`
- generated or available tests: `available_tests`, `tests`, `testgen`, `generated_tests`

Unknown fields must be preserved under `metadata.original_case`; the workflow never consumes raw c-CRAB fields directly.

Reference comments and generated tests are treated as evaluation-only data. They remain in the canonical model for offline evaluation and quality filtering, but they are excluded from rendered review-agent prompts to avoid ground-truth leakage.

## 5. How c-CRAB Evaluates Tool Findings

c-CRAB evaluates tool findings through a test-based process. Human review comments are transformed into executable tests. A review tool produces findings for the PR. A coding agent then attempts to resolve the issue using those findings, and the benchmark measures whether the generated resolution passes the relevant tests.

The paper reports pass rate as a test-based measure of whether agent-generated review feedback helped produce a correct resolution. Evaluated tools include PR-Agent, Claude Code, Codex, and Devin Review.

## 6. Result JSON Format for This Agent

This repository exports c-CRAB-compatible tool result JSON only:

```json
{
  "tools": {
    "<tool_name>": {
      "success": true,
      "num_findings": 1,
      "findings": [
        {
          "file": "src/foo.py",
          "line": 42,
          "type": "Robustness",
          "description": "Problem: ... Evidence: ... Suggested fix: ... Suggested test: ..."
        }
      ],
      "raw_output_file": null,
      "elapsed_seconds": 0.0,
      "error": null
    }
  }
}
```

## 7. Intentionally Out of Scope

- Docker environment building.
- Test generation.
- Claude Code agent resolution.
- Full c-CRAB official evaluation pipeline.

This first version implements a defensive c-CRAB-style input adapter, a model-driven LangGraph workflow, and a compatible result exporter.
