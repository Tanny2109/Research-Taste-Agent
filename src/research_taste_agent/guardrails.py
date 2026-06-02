from __future__ import annotations

from research_taste_agent.models import GuardrailDecision, TutorResponse

SHORTCUT_PHRASES = [
    "you should definitely",
    "the right answer",
    "the correct research direction",
    "use this final claim",
]


def review_tutor_output(response: TutorResponse) -> GuardrailDecision:
    violations: list[str] = []
    revision_instructions: list[str] = []

    for claim in response.claims:
        if claim.requires_citation and not claim.source_refs:
            violations.append("missing_citation")
            revision_instructions.append(
                f"Add a source reference or relabel the unsupported claim: {claim.claim}"
            )

    combined_text = f"{response.grounded_conclusion}\n{response.decision_prompt}".lower()
    if any(phrase in combined_text for phrase in SHORTCUT_PHRASES):
        violations.append("shortcutting_user_judgment")
        revision_instructions.append(
            "Replace final-answer language with criteria, tradeoffs, and a discriminating question."
        )

    if (
        response.model_prior_background
        and "model-prior" not in response.model_prior_background.lower()
    ):
        violations.append("unlabeled_model_prior")
        revision_instructions.append("Prefix background with 'Model-prior background'.")

    return GuardrailDecision(
        passed=not violations,
        violations=violations,
        revision_instructions=revision_instructions,
    )
