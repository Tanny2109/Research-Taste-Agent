from research_taste_agent.results import analyze_result_artifact


def test_result_analysis_surfaces_confounds_and_bounded_claim() -> None:
    analysis = analyze_result_artifact(
        hypothesis="Retrieval reduces unsupported claims",
        metrics={"unsupported_claim_rate": 0.12},
        baselines=["no-retrieval tutor"],
        known_controls=["same prompt set"],
        missing_controls=["same model temperature", "blind human review"],
        desired_claim_strength="proves",
    )

    assert "same model temperature" in analysis["confounds"][0]
    assert "does not prove" in analysis["bounded_claim"]
    assert analysis["next_tests"]
