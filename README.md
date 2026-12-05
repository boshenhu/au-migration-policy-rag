# Australia Migration & Education Policy RAG

English-first, citation-first RAG system over official Australian migration and education policy sources.

## Positioning

This project is a policy research assistant, not a migration agent.

It answers questions about:
- Visa categories and eligibility frameworks
- Occupation lists and SkillSelect
- State or territory nomination
- Student policy, CRICOS, and official study requirements
- Time-sensitive policy versions and official source changes

It does not:
- Recommend a specific visa, course, state, or pathway
- Predict approval odds or future policy changes
- Replace advice from official channels or a registered migration agent

## Core principles

- English-first across the repository, code, docs, and prompts
- Official sources only
- Every factual claim carries a citation
- Eval-first: the system is judged against a fixed golden set
- Refusal and safety boundaries are part of the product, not an afterthought

## Repository layout

```text
au-migration-policy-rag/
|-- docs/
|   |-- project-position.md
|   |-- metadata-schema.md
|   |-- week-01-plan.md
|   |-- evaluation-plan.md
|   `-- decision-log.md
|-- data/
|   |-- seed_sources.csv
|   `-- documents/
|       `-- README.md
|-- eval/
|   |-- golden_questions.candidates.jsonl
|   `-- golden_questions.seed.jsonl
|-- src/
|   |-- ingestion/
|   |-- retrieval/
|   |-- generation/
|   `-- api/
`-- tests/
```

## Key documents

- [Project position](docs/project-position.md)
- [Metadata schema](docs/metadata-schema.md)
- [Week 1 plan](docs/week-01-plan.md)
- [Evaluation plan](docs/evaluation-plan.md)
- [Golden question lifecycle](docs/golden-question-lifecycle.md)
- [Retrieval schema](docs/retrieval-schema.md)
- [Decision log](docs/decision-log.md)

## Seed corpus

The current seed corpus contains 11 registered sources. See `data/seed_sources.csv`. Source documents are stored in `data/documents/` with provenance notes.

## Golden set

The current golden set contains 13 questions across visa policy, occupation and SkillSelect, study and CRICOS, and refusal. It uses schema v2 with `expected_answer` and `must_refuse`. See `eval/golden_questions.seed.jsonl`.

New questions start as evidence-backed candidates in `eval/golden_questions.candidates.jsonl`. They are promoted only after human review, following `docs/golden-question-lifecycle.md`.

## Current milestone

Vertical slice:
- 11 registered sources
- BM25 + vector retrieval + RRF
- One LLM generation path
- 13 quality-gated golden questions
- A repeatable evaluation report
## Run local ingestion

Install the development environment and run the first three official pages:

```powershell
uv run python -m src.ingestion.cli --limit 3
```

To ingest the captured legislative PDF:

```powershell
uv run python -m src.ingestion.cli --source-ids legislation_f2026l01607
```

## Validate evaluation data

```powershell
uv run python -m src.evaluation.cli
```

This checks the active golden set and candidate queue for schema, source, identifier, duplicate, and review-contract violations.

## Run BM25 baseline

```powershell
uv run python -m src.retrieval.cli
```

This evaluates the candidate questions against the current ingestion chunks and writes `artifacts/retrieval/bm25-baseline.jsonl`.

## Ingestion artifacts

Artifacts are written to `artifacts/ingestion` and are intentionally not committed. Each run stores raw HTML or PDF bytes, extracted text, document metadata, and structure-aware chunks in `chunks.jsonl`. The HTML extractor reads both visible HTML and Home Affairs hidden page-schema fields. Local PDF sources are extracted with `pdfplumber`, preserve page boundaries, and store `page_count`.
