from __future__ import annotations

from typing import Any


def analyze_result_artifact(
    *,
    hypothesis: str,
    metrics: dict[str, float | int | str],
    baselines: list[str],
    known_controls: list[str],
    missing_controls: list[str],
    desired_claim_strength: str,
) -> dict[str, Any]:
    confounds = [f"Missing control: {control}" for control in missing_controls]
    baseline_gap = (
        "At least one baseline is present."
        if baselines
        else "No baseline is provided, so the result cannot rule out simpler explanations."
    )
    metric_summary = ", ".join(f"{name}={value}" for name, value in metrics.items())
    bounded_claim = (
        f"The result is consistent with '{hypothesis}', but it does not prove it. "
        f"Given {metric_summary}, the safer claim is that the tested setup shows evidence "
        f"worth probing against the listed baselines and missing controls."
    )
    if desired_claim_strength.lower() in {"proves", "proven", "definitive"}:
        bounded_claim = "This does not prove the hypothesis. " + bounded_claim
    return {
        "sanity_checks": [
            f"Baselines: {baseline_gap}",
            f"Known controls: {', '.join(known_controls) if known_controls else 'none supplied'}",
        ],
        "confounds": confounds,
        "baseline_gaps": [] if baselines else ["Add a baseline before making a comparative claim."],
        "bounded_claim": bounded_claim,
        "next_tests": [
            "Repeat the comparison with the same decoding and evaluation settings.",
            "Ask a blind reviewer to label unsupported claims without knowing the condition.",
            "Add an ablation that isolates retrieval from prompt wording changes.",
        ],
    }
