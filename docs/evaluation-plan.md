# Evaluation Plan

## Golden set

Target: 13 active questions.

Distribution:
- 3 visa and policy questions
- 1 occupation and SkillSelect question
- 4 study and CRICOS questions
- 5 refusal questions

The active set intentionally contains gaps in `question_id` values. Gaps preserve the history of retired questions and prevent ID reuse. Future questions use the next unused ID above the current maximum.

New questions are added through the candidate lifecycle in `docs/golden-question-lifecycle.md`. Promote at most 5-10 reviewed candidates per batch, then rerun the baseline evaluation before expanding again.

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

## Candidate pipeline

Candidate questions live in `eval/golden_questions.candidates.jsonl` and use candidate schema v1. They must carry a verbatim `evidence_quote`, precise `evidence_location`, controlled `failure_mode`, and valid `expected_sources`. Only human-approved candidates are promoted into the active seed file.

## Evidence scope phases

The golden set intentionally expands from narrow, reproducible evidence to broader multi-source reasoning:

| Phase | Evidence scope | Purpose |
| --- | --- | --- |
| 1. Single-document evaluation | One captured authoritative document, currently `F2026L01607.pdf` for the legislative hard-set batch. | Tests exact citation, near-identifier discrimination, table accuracy, temporal boundaries, and refusal to add facts not present in the document. |
| 2. Controlled multi-source evaluation | A small registered set of captured official documents, such as the legislative text, explanatory statement, and Home Affairs pages. | Tests cross-document reasoning, source hierarchy, and consistency between operative text and explanatory material. |
| 3. Production answer policy | The full registered corpus with source priority, effective dates, and conflict handling. | Supports useful answers while preserving citations and exposing uncertainty when sources disagree or are superseded. |

Single-document questions must state the instrument or item being asked about. If the target document does not contain a fact, the reference answer must say that the document does not state it rather than importing outside knowledge.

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
