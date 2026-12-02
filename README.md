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
├── docs/
│   ├── project-position.md
│   ├── week-01-plan.md
│   ├── evaluation-plan.md
│   └── decision-log.md
├── data/
│   └── seed_sources.csv
├── eval/
│   └── golden_questions.seed.jsonl
├── src/
│   ├── ingestion/
│   ├── retrieval/
│   ├── generation/
│   └── api/
└── tests/
```

## Current milestone

Vertical slice:
- 20 to 30 official pages
- BM25 + vector retrieval + RRF
- One LLM generation path
- 20 golden questions
- A repeatable evaluation report
