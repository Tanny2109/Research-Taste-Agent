from research_taste_agent.evals import load_golden_cases


def test_load_golden_cases() -> None:
    cases = load_golden_cases("evals/golden_cases.jsonl")

    assert len(cases) == 5
    assert cases[0]["id"] == "grounded_lit_synthesis"
    assert "uses_corpus_citations" in cases[0]["expected_behavior"]
