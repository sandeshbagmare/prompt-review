from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    """Return a Wilson score interval for one declared binomial sample."""
    if isinstance(successes, bool) or not isinstance(successes, int):
        raise TypeError("successes must be an integer")
    if isinstance(total, bool) or not isinstance(total, int):
        raise TypeError("total must be an integer")
    if successes < 0 or total < 0:
        raise ValueError("successes and total must be non-negative integers")
    if successes > total:
        raise ValueError("successes cannot exceed total")
    if isinstance(z, bool) or not isinstance(z, (int, float)):
        raise TypeError("z must be numeric")
    if not math.isfinite(z) or z <= 0:
        raise ValueError("z must be a positive finite number")
    if total == 0:
        return None

    proportion = successes / total
    z_squared = z * z
    denominator = 1 + z_squared / total
    center = (proportion + z_squared / (2 * total)) / denominator
    margin = z * math.sqrt(
        proportion * (1 - proportion) / total + z_squared / (4 * total * total)
    ) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def summarize_trials(trials: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarize outcomes by case; repeats stay nested and pooled results stay descriptive."""
    cases: dict[str, dict[str, int]] = defaultdict(
        lambda: {"passed": 0, "total": 0, "provider_errors": 0, "incomplete_generations": 0}
    )
    completed_passes = 0
    completed = 0
    provider_errors = 0
    incomplete = 0

    for trial in trials:
        if "case_id" not in trial:
            raise ValueError("each trial requires case_id")
        case_id = str(trial["case_id"])
        case = cases[case_id]
        if trial.get("provider_error") is not None:
            case["provider_errors"] += 1
            provider_errors += 1
            continue
        if trial.get("completion_status", "complete") != "complete":
            case["incomplete_generations"] += 1
            incomplete += 1
            continue
        passed = trial.get("passed")
        if not isinstance(passed, bool):
            raise TypeError("completed trials require a boolean passed value")
        case["total"] += 1
        completed += 1
        if passed:
            case["passed"] += 1
            completed_passes += 1

    case_results = {
        case_id: {
            **counts,
            "pass_rate": counts["passed"] / counts["total"] if counts["total"] else None,
        }
        for case_id, counts in cases.items()
    }
    return {
        "case_count": len(case_results),
        "generation_count": len(trials),
        "completed_generation_count": completed,
        "provider_error_count": provider_errors,
        "incomplete_generation_count": incomplete,
        "cases": case_results,
        "pooled_pass_rate": completed_passes / completed if completed else None,
        "interpretation": "descriptive; no pooled confidence interval",
    }
