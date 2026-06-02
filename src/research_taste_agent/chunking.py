from research_taste_agent.models import CorpusChunk


def normalize_chunk_ids(chunks: list[CorpusChunk]) -> list[CorpusChunk]:
    counters: dict[str, int] = {}
    normalized: list[CorpusChunk] = []
    for chunk in chunks:
        counters[chunk.source_id] = counters.get(chunk.source_id, 0) + 1
        normalized.append(
            chunk.model_copy(update={"chunk_id": f"{chunk.source_id}:c{counters[chunk.source_id]}"})
        )
    return normalized
