from __future__ import annotations

from research_taste_agent.models import ClaimLedgerEntry


def build_claim_ledger(raw_claims: list[dict]) -> list[ClaimLedgerEntry]:
    return [ClaimLedgerEntry.model_validate(raw_claim) for raw_claim in raw_claims]
