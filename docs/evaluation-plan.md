# Evaluation Plan

## Golden set

Target: 50 questions.

Distribution:
- 20 visa and policy questions
- 10 occupation and SkillSelect questions
- 10 study and CRICOS questions
- 5 temporal and version questions
- 5 refusal questions

## Baselines

Compare:
- LLM-only, no RAG
- BM25-only
- Vector-only
- BM25 + vector + RRF
- BM25 + vector + RRF + reranker

## Metrics

- Source authority
- Temporal correctness
- Metadata accuracy
- Table accuracy
- Refusal quality
- Trace completeness
