from __future__ import annotations

import math
import re
from collections import Counter

from research_taste_agent.models import CorpusChunk, CorpusSearchResult
from research_taste_agent.storage import DataStore


class LocalCorpusIndex:
    def __init__(self, store: DataStore) -> None:
        self.store = store

    def upsert_chunks(self, workspace_id: str, chunks: list[CorpusChunk]) -> None:
        new_ids = {new_chunk.chunk_id for new_chunk in chunks}
        existing = {
            chunk.chunk_id: chunk
            for chunk in self.list_chunks(workspace_id)
            if chunk.chunk_id not in new_ids
        }
        for chunk in chunks:
            existing[chunk.chunk_id] = chunk
        self.store.write_json(
            workspace_id,
            "chunks.json",
            [chunk.model_dump(mode="json") for chunk in existing.values()],
        )

    def list_chunks(self, workspace_id: str) -> list[CorpusChunk]:
        raw_chunks = self.store.read_json(workspace_id, "chunks.json", [])
        return [CorpusChunk.model_validate(item) for item in raw_chunks]

    def search(
        self, workspace_id: str, query: str, *, max_results: int = 6
    ) -> list[CorpusSearchResult]:
        query_terms = _terms(query)
        if not query_terms:
            return []
        results: list[CorpusSearchResult] = []
        for chunk in self.list_chunks(workspace_id):
            score = _score(query_terms, _terms(chunk.text))
            if score <= 0:
                continue
            matched_terms = ", ".join(sorted(query_terms & _terms(chunk.text)))
            results.append(
                CorpusSearchResult(
                    chunk=chunk,
                    score=score,
                    relevance_reason=f"Matched query terms: {matched_terms}",
                    support_relation="contextualizes",
                )
            )
        return sorted(results, key=lambda result: result.score, reverse=True)[:max_results]


def _terms(text: str) -> set[str]:
    return {term for term in re.findall(r"[a-z0-9]+", text.lower()) if len(term) > 2}


def _score(query_terms: set[str], chunk_terms: set[str]) -> float:
    overlap = query_terms & chunk_terms
    if not overlap:
        return 0.0
    term_counts = Counter(chunk_terms)
    raw = sum(term_counts[term] for term in overlap)
    return raw / math.sqrt(max(len(chunk_terms), 1))
