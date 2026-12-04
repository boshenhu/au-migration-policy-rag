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
|   `-- seed_sources.csv
|-- eval/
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
- [Decision log](docs/decision-log.md)

## Seed corpus

The current seed corpus contains 30 official Australian migration and education pages. See `data/seed_sources.csv`.

## Golden set

The current golden set contains 50 questions across visa policy, occupation and SkillSelect, study and CRICOS, temporal handling, and refusal. It uses schema v2 with `expected_answer` and `must_refuse`. See `eval/golden_questions.seed.jsonl`.

## Current milestone

Vertical slice:
- 30 official pages
- BM25 + vector retrieval + RRF
- One LLM generation path
- 50 golden questions
- A repeatable evaluation report
## Run local ingestion

Install the development environment and run the first three official pages:

```powershell
uv run python -m src.ingestion.cli --limit 3
```

Artifacts are written to `artifacts/ingestion` and are intentionally not committed. The extractor reads both visible HTML and Home Affairs hidden page-schema fields.