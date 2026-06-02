from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from research_taste_agent.chunking import normalize_chunk_ids
from research_taste_agent.models import CorpusChunk, SourceRecord, SourceType
from research_taste_agent.source_registry import SourceRegistry


class SourceIntake:
    def __init__(self, registry: SourceRegistry) -> None:
        self.registry = registry

    def ingest_note(
        self, *, workspace_id: str, path: Path
    ) -> tuple[SourceRecord, list[CorpusChunk]]:
        text = path.read_text(encoding="utf-8")
        record = self.registry.register_source(
            workspace_id=workspace_id,
            source_type=SourceType.NOTE,
            title=_first_heading(text) or path.stem,
            original_uri=str(path),
            content=text.encode("utf-8"),
            metadata={"format": "markdown"},
            quality_flags=[],
        )
        return record, normalize_chunk_ids(_chunks_from_markdown(workspace_id, record, text))

    def ingest_pdf(
        self, *, workspace_id: str, path: Path
    ) -> tuple[SourceRecord, list[CorpusChunk]]:
        reader = PdfReader(str(path))
        page_texts: list[tuple[int, str]] = []
        quality_flags: list[str] = []
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if not text.strip():
                quality_flags.append(f"empty_or_unreadable_page:{index}")
            page_texts.append((index, text))
        content = "\n\n".join(text for _, text in page_texts)
        record = self.registry.register_source(
            workspace_id=workspace_id,
            source_type=SourceType.PDF,
            title=path.stem,
            original_uri=str(path),
            content=content.encode("utf-8"),
            metadata={"pages": len(page_texts)},
            quality_flags=quality_flags,
        )
        chunks: list[CorpusChunk] = []
        for page_number, page_text in page_texts:
            chunks.extend(_chunks_from_text(workspace_id, record, page_text, page=page_number))
        return record, normalize_chunk_ids(chunks)

    def ingest_exact_url(
        self, *, workspace_id: str, url: str
    ) -> tuple[SourceRecord, list[CorpusChunk]]:
        parsed = urlparse(url)
        if parsed.scheme == "file":
            html = Path(parsed.path).read_text(encoding="utf-8")
        else:
            response = httpx.get(url, follow_redirects=False, timeout=15)
            response.raise_for_status()
            html = response.text

        title, text = _html_to_text(html)
        record = self.registry.register_source(
            workspace_id=workspace_id,
            source_type=SourceType.LINK,
            title=title or url,
            original_uri=url,
            content=html.encode("utf-8"),
            metadata={"capture_mode": "exact_url_only"},
            quality_flags=[],
        )
        return record, normalize_chunk_ids(_chunks_from_markdown(workspace_id, record, text))

    def record_blocked_url(
        self, *, workspace_id: str, url: str, reason: str
    ) -> tuple[SourceRecord, list[CorpusChunk]]:
        record = self.registry.register_source(
            workspace_id=workspace_id,
            source_type=SourceType.LINK,
            title=url,
            original_uri=url,
            content=f"blocked:{url}:{reason}".encode(),
            metadata={"capture_mode": "exact_url_only", "block_reason": reason},
            quality_flags=[f"url_capture_blocked: {reason}"],
            capture_status="blocked",
        )
        return record, []


def _first_heading(text: str) -> str | None:
    match = re.search(r"^#\s+(.+)$", text, flags=re.MULTILINE)
    return match.group(1).strip() if match else None


def _html_to_text(html: str) -> tuple[str | None, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    lines: list[str] = []
    for element in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = element.get_text(" ", strip=True)
        if not text:
            continue
        if element.name in {"h1", "h2", "h3"}:
            level = {"h1": "#", "h2": "##", "h3": "###"}[element.name]
            lines.append(f"{level} {text}")
        else:
            lines.append(text)
    return title, "\n\n".join(lines)


def _chunks_from_markdown(
    workspace_id: str, record: SourceRecord, text: str
) -> list[CorpusChunk]:
    chunks: list[CorpusChunk] = []
    current_heading: list[str] = []
    parts = re.split(r"(?m)^(#{1,3})\s+(.+)$", text)
    if len(parts) == 1:
        return _chunks_from_text(workspace_id, record, text, heading_path=current_heading)

    prefix = parts[0].strip()
    offset = len(parts[0])
    if prefix:
        chunks.extend(_chunks_from_text(workspace_id, record, prefix, heading_path=[]))
    for i in range(1, len(parts), 3):
        level = len(parts[i])
        heading = parts[i + 1].strip()
        body = parts[i + 2].strip()
        current_heading = current_heading[: level - 1] + [heading]
        start = text.find(body, offset) if body else offset
        offset = start + len(body)
        chunks.extend(
            _chunks_from_text(
                workspace_id,
                record,
                body,
                heading_path=current_heading,
                char_base=max(start, 0),
            )
        )
    return chunks


def _chunks_from_text(
    workspace_id: str,
    record: SourceRecord,
    text: str,
    *,
    page: int | None = None,
    heading_path: list[str] | None = None,
    char_base: int = 0,
) -> list[CorpusChunk]:
    heading_path = heading_path or []
    paragraphs = [
        paragraph.strip() for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()
    ]
    chunks: list[CorpusChunk] = []
    cursor = char_base
    for paragraph in paragraphs:
        start = max(text.find(paragraph, max(cursor - char_base, 0)), 0) + char_base
        end = start + len(paragraph)
        chunk_number = len(chunks) + 1
        chunks.append(
            CorpusChunk(
                workspace_id=workspace_id,
                source_id=record.source_id,
                chunk_id=f"{record.source_id}:c{chunk_number}",
                text=paragraph,
                title=record.title,
                page=page,
                heading_path=heading_path,
                char_start=start,
                char_end=end,
                extraction_confidence=0.95 if paragraph else 0.0,
            )
        )
        cursor = end
    return chunks
