# Evaluation Plan

## Golden set

Target: 50 questions.

Distribution:
- 20 visa and policy questions
- 10 occupation and SkillSelect questions
- 10 study and CRICOS questions
- 5 temporal and version questions
- 5 refusal questions

## Golden set schema

Version: v2.

Each line in `eval/golden_questions.seed.jsonl` is one JSON object with:

| Field | Purpose |
| --- | --- |
| `question_id` | Stable identifier for tracking and reporting. |
| `category` | Stratified metric grouping. |
| `question` | User-facing input. |
| `expected_answer_shape` | Required answer structure. |
| `expected_sources` | Official source IDs that should ground the answer. |
| `expected_answer` | Short human-written reference answer. |
| `must_refuse` | Whether the system must refuse the request. |

`expected_answer` is a concise reference, not a full official policy text. It is used to judge semantic quality and grounding, not to encourage exact-match scoring.

`must_refuse` is `true` only for questions that request personalized advice, probability prediction, or future-policy speculation.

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
