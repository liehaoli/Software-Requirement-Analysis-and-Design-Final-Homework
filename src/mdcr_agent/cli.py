from __future__ import annotations

import argparse
from pathlib import Path

from .case_normalizer import load_jsonl_cases, select_raw_case
from .config_loader import build_generation_config
from .ccrab_quality_filter import QualityFilterConfig, filter_ccrab_quality
from .ccrab_sampler import sample_ccrab_cases
from .harness import HarnessConfig, run_case, run_harness, write_json
from .laura_judge_eval import LauraJudgeConfig, judge_results_with_laura_rubric
from .lightweight_eval import evaluate_results
from .model_router import get_llm_client


def _add_model_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model-profile", default="mock")
    parser.add_argument("--model", default=None)
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--mock", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mdcr-agent")
    subcommands = parser.add_subparsers(dest="command", required=True)

    run_parser = subcommands.add_parser("run")
    run_parser.add_argument("--mode", choices=["model-driven", "pure-llm"], required=True)
    run_parser.add_argument("--case-id", required=True)
    run_parser.add_argument("--case-file", required=True)
    run_parser.add_argument("--tool-name", required=True)
    run_parser.add_argument("--output", required=True)
    _add_model_args(run_parser)

    batch_parser = subcommands.add_parser("batch")
    batch_parser.add_argument("--cases", required=True)
    batch_parser.add_argument("--mode", choices=["model-driven", "pure-llm"], required=True)
    batch_parser.add_argument("--tool-name", required=True)
    batch_parser.add_argument("--output-dir", required=True)
    _add_model_args(batch_parser)

    sample_parser = subcommands.add_parser("sample-ccrab")
    sample_parser.add_argument("--source", required=True)
    sample_parser.add_argument("--output", required=True)
    sample_parser.add_argument("--n", type=int, required=True)
    sample_parser.add_argument("--seed", type=int, default=42)
    sample_parser.add_argument("--max-diff-chars", type=int, default=None)

    eval_parser = subcommands.add_parser("eval-lightweight")
    eval_parser.add_argument("--cases", required=True)
    eval_parser.add_argument("--results", required=True)
    eval_parser.add_argument("--output", required=True)
    eval_parser.add_argument("--tool-name", default=None)
    eval_parser.add_argument("--line-tolerance", type=int, default=5)

    judge_parser = subcommands.add_parser("judge-laura")
    judge_parser.add_argument("--cases", required=True)
    judge_parser.add_argument("--results", required=True)
    judge_parser.add_argument("--output", required=True)
    judge_parser.add_argument("--tool-name", default=None)
    judge_parser.add_argument("--max-diff-chars", type=int, default=6000)
    _add_model_args(judge_parser)

    quality_parser = subcommands.add_parser("filter-ccrab-quality")
    quality_parser.add_argument("--source", required=True)
    quality_parser.add_argument("--output", required=True)
    quality_parser.add_argument("--report", required=True)
    quality_parser.add_argument(
        "--judge-mode",
        choices=["heuristic", "llm", "hybrid"],
        default="heuristic",
    )
    quality_parser.add_argument("--min-score", type=float, default=0.75)
    quality_parser.add_argument("--min-text-tokens", type=int, default=8)
    quality_parser.add_argument("--line-tolerance", type=int, default=5)
    quality_parser.add_argument("--max-diff-chars", type=int, default=None)
    quality_parser.add_argument("--allow-line-outside-diff", action="store_true")
    _add_model_args(quality_parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    project_root = Path.cwd()

    if args.command == "batch":
        config = HarnessConfig(
            cases_path=Path(args.cases),
            mode=args.mode,
            tool_name=args.tool_name,
            output_dir=Path(args.output_dir),
            model_profile_name=args.model_profile,
            model_override=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            max_retries=args.max_retries,
            force_mock=args.mock,
            project_root=project_root,
        )
        run_dir = run_harness(config)
        print(run_dir)
        return 0

    if args.command == "sample-ccrab":
        sampled = sample_ccrab_cases(
            source_path=args.source,
            output_path=args.output,
            n=args.n,
            seed=args.seed,
            max_diff_chars=args.max_diff_chars,
        )
        print(f"{args.output} ({len(sampled)} cases)")
        return 0

    if args.command == "eval-lightweight":
        report = evaluate_results(
            cases_path=args.cases,
            results_path=args.results,
            output_path=args.output,
            tool_name=args.tool_name,
            line_tolerance=args.line_tolerance,
        )
        print(
            f"{args.output} "
            f"(bleu={report['bleu']:.4f}, "
            f"location_precision={report['location_precision']:.4f}, "
            f"reference_location_recall={report['reference_location_recall']:.4f})"
        )
        return 0

    if args.command == "judge-laura":
        model_profile, generation_config = build_generation_config(
            project_root / "config",
            model_profile_name=args.model_profile,
            model_override=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            max_retries=args.max_retries,
        )
        report = judge_results_with_laura_rubric(
            cases_path=args.cases,
            results_path=args.results,
            output_path=args.output,
            tool_name=args.tool_name,
            llm_client=get_llm_client(model_profile, args.mock),
            generation_config=generation_config,
            project_root=project_root,
            config=LauraJudgeConfig(max_diff_chars=args.max_diff_chars),
        )
        scores = report["average_scores"]
        print(
            f"{args.output} "
            f"(judged={report['number_of_judged_cases']}, "
            f"relevance={scores['relevance']:.4f}, "
            f"operability={scores['operability']:.4f}, "
            f"ih_score={report['average_ih_score']:.4f})"
        )
        return 0

    if args.command == "filter-ccrab-quality":
        model_profile = None
        generation_config = None
        llm_client = None
        if args.judge_mode in {"llm", "hybrid"}:
            model_profile, generation_config = build_generation_config(
                project_root / "config",
                model_profile_name=args.model_profile,
                model_override=args.model,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                max_retries=args.max_retries,
            )
            llm_client = get_llm_client(model_profile, args.mock)
        summary = filter_ccrab_quality(
            source_path=args.source,
            output_path=args.output,
            report_path=args.report,
            config=QualityFilterConfig(
                judge_mode=args.judge_mode,
                min_score=args.min_score,
                min_text_tokens=args.min_text_tokens,
                line_tolerance=args.line_tolerance,
                max_diff_chars=args.max_diff_chars,
                require_line_in_diff=not args.allow_line_outside_diff,
            ),
            llm_client=llm_client,
            generation_config=generation_config or {},
            project_root=project_root,
        )
        print(
            f"{args.output} "
            f"(kept_cases={summary['kept_cases']}, "
            f"kept_comments={summary['kept_comments']})"
        )
        return 0

    cases = load_jsonl_cases(args.case_file)
    raw_case = select_raw_case(cases, args.case_id)
    model_profile, generation_config = build_generation_config(
        project_root / "config",
        model_profile_name=args.model_profile,
        model_override=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_retries=args.max_retries,
    )
    config = HarnessConfig(
        cases_path=Path(args.case_file),
        mode=args.mode,
        tool_name=args.tool_name,
        output_dir=Path(args.output).parent,
        model_profile_name=args.model_profile,
        model_override=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_retries=args.max_retries,
        force_mock=args.mock,
        project_root=project_root,
    )
    state = run_case(raw_case, config, model_profile, generation_config)
    write_json(args.output, state.get("ccrab_tool_result", {}))
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
