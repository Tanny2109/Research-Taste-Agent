# Research Taste Agent

A corpus-first research taste tutor. V1 helps users analyze uploaded papers, exact submitted links, pasted posts, notes, and result artifacts while teaching research judgment through critique and nudges.

## V1 Boundaries

- Uses only user-provided corpus sources as evidence.
- Does not run live web search or autonomous literature discovery.
- Labels model-prior background when it is used.
- Preserves user agency: it can critique, scaffold, and ask discriminating questions, but it does not choose the final research direction or final claim for the user.

## Local Setup

```bash
uv sync --extra dev
cp .env.example .env
uv run pytest -q
```

## Planned Demo Flow

```bash
uv run rta ingest-note --workspace demo --path tests/fixtures/sample_note.md
uv run rta ingest-url --workspace demo --url file://$(pwd)/tests/fixtures/sample_blog.html
uv run rta ask --workspace demo "What evidence in my corpus supports the result?"
```

## Local Chat UI

```bash
./dev.sh
```

Then open `http://127.0.0.1:7860`.

The UI lets you upload multiple PDFs, indexes them into the local `.rta/` workspace, and chats over the indexed corpus. If `OPENAI_API_KEY` is present in `.env`, chat answers use `RTA_MODEL`; otherwise the app uses the deterministic grounded fallback.

## Review Gate

Before adding UI, hosted deployment, live web search, hidden specialist agents, or autonomous literature discovery, run:

```bash
uv run pytest -q
uv run ruff check .
```

Then inspect:

- `docs/v1-behavior-contract.md`
- `evals/golden_cases.jsonl`
- `.rta/demo/traces.jsonl` after a demo run
