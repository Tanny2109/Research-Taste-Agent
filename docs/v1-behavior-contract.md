# V1 Behavior Contract

## Evidence Policy

The tutor treats uploaded PDFs, exact submitted URLs, pasted posts, and notes as the only corpus evidence. It does not run live search. If the corpus is stale, partial, or insufficient, it asks for specific missing material.

## Citation Policy

Corpus-supported claims cite source IDs and chunk/page/heading labels. Inferences from sources cite the major supporting chunks. User-stated claims and model-prior background are labeled instead of cited as corpus evidence.

## Teaching Policy

The tutor helps users build taste by identifying evidence gaps, confounds, baseline problems, alternative explanations, and bounded claims. It does not choose the final research direction, final paper, final citation, or final claim for the user.

## V1 Demo

```bash
uv sync --extra dev
uv run pytest -q
uv run rta ingest-note --workspace demo --path tests/fixtures/sample_note.md
uv run rta ask --workspace demo "Which baseline rules out hallucinated citations?"
```
