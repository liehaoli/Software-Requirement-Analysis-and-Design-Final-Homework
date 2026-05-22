from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from .case_normalizer import load_jsonl_cases, raw_case_diff, raw_reference_comments


def has_reference_comments(raw_case: dict[str, Any]) -> bool:
    return bool(raw_reference_comments(raw_case))


def sample_ccrab_cases(
    source_path: str | Path,
    output_path: str | Path,
    n: int,
    seed: int = 42,
    max_diff_chars: int | None = None,
) -> list[dict[str, Any]]:
    cases = load_jsonl_cases(source_path)
    candidates: list[dict[str, Any]] = []
    for case in cases:
        if not has_reference_comments(case):
            continue
        diff = raw_case_diff(case)
        if max_diff_chars is not None and len(diff) > max_diff_chars:
            continue
        candidates.append(case)

    rng = random.Random(seed)
    if n < len(candidates):
        sampled = rng.sample(candidates, n)
    else:
        sampled = list(candidates)

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for case in sampled:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")
    return sampled
