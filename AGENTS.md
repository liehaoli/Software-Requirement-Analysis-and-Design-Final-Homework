# Agent Instructions

## Coding Rules

- Keep the workflow model-driven: do not collapse the model-driven path into one prompt.
- c-CRAB raw fields should only be handled by `CCRABAdapter` or `case_normalizer`.
- LangGraph nodes should consume the Canonical Review Case Model and semantic review models.
- Preserve unknown input fields under `metadata.original_case`.
- Render prompts with empty optional fields omitted.
- Do not hard-code, print, persist, or test with API keys or credentials.

## Test Commands

Run all tests:

```bash
pytest
```

Run CLI smoke tests with the mock model:

```bash
python -m mdcr_agent.cli batch --cases benchmark/sample_ccrab_cases.jsonl --mode model-driven --tool-name model-driven --output-dir experiments/harness_runs --model-profile mock --mock --max-retries 2
```

## Determinism

- Tests must be offline and deterministic.
- Use the `mock` model profile in tests.
- Do not call real APIs from pytest.

## Update Tests When Changing

Update tests whenever changing schemas, c-CRAB adapter behavior, output parsing, prompt rendering, model routing, self-check rules, harness persistence, or the LangGraph workflow.

