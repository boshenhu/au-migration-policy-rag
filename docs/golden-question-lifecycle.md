# Golden Question Lifecycle

## Purpose

The golden set is an evaluation contract, not a question-generation exercise. It exists to expose specific failure modes that matter in citation-first policy retrieval: temporal drift, near-identifier confusion, exemption boundaries, cross-section reasoning, and unsupported claims.

Quality is more important than volume. A small, evidence-locked, human-reviewed set is more useful than a large generated set with unverified answers.

## Files

- `eval/golden_questions.candidates.jsonl`: evidence-backed candidates awaiting review.
- `eval/golden_questions.seed.jsonl`: reviewed active questions used by evaluation runs.

Active `question_id` values may contain gaps after questions are retired. Gaps are intentional: they preserve the audit trail and prevent ID reuse.

Candidates never enter the seed file automatically. Promotion is always a deliberate human action.

## Candidate schema

Version: candidate-v1.

| Field | Required | Purpose |
| --- | --- | --- |
| `candidate_id` | yes | Stable candidate identifier, sequential from `c001`. Never reused. |
| `status` | yes | `draft`, `evidence-locked`, `approved`, or `rejected`. |
| `category` | yes | Evaluation stratum, such as `regulation-temporal` or `home-affairs-policy`. |
| `question` | yes | Natural user-facing question. |
| `expected_answer` | yes | Human-verifiable reference answer. |
| `expected_sources` | yes | One or more IDs from `data/seed_sources.csv`. |
| `failure_mode` | yes | Controlled reason this question deserves a place in the set. |
| `evidence_quote` | yes | Verbatim supporting quote from an official captured document. |
| `evidence_location` | yes | Precise location, such as section, schedule, item, or page. |
| `evidence_document_id` | evidence-locked and approved | Captured document ID that locks the evidence to a snapshot. |
| `reviewer` | approved and rejected | Human reviewer name or initials. |
| `verified_at` | approved and rejected | ISO-8601 UTC review timestamp. |
| `review_notes` | rejected | Reason the candidate was rejected. |

Allowed `failure_mode` values:

- `near-number-confusion`
- `temporal-drift`
- `exemption-boundary`
- `cross-section-reasoning`
- `table-accuracy`
- `citation-traceability`
- `source-authority`
- `calculation`

## Expansion workflow

1. Select one narrow source family, such as one legislative instrument plus its official explanatory material.
2. Capture the source and record the document ID, URL, timestamp, and text hash.
3. Extract evidence cards containing a verbatim quote, precise location, and effective date where relevant.
4. Generate candidate questions from those evidence cards only.
5. Reject candidates that are broad, ambiguous, personalized, or answerable only through speculation.
6. Mark a candidate `evidence-locked` only after the quote and location match the captured document.
7. Review the question, expected answer, source mapping, and failure mode. Record `reviewer` and `verified_at`.
8. Promote a maximum of 5-10 approved candidates per batch into the seed set.
9. Run baseline retrieval and generation evaluation before adding another batch.

## Promotion rules

- Use the next unused `qNNN`; never reuse or renumber an existing question ID.
- Remove the promoted candidate from the candidate file after adding the seed row.
- Keep rejected candidates for audit only if their failure provides useful information; otherwise delete them.
- If policy changes, mark the old seed question `deprecated` in the reporting layer and create a new question ID. Do not silently rewrite history.

## Quality gates

A candidate is not promotable if:

- The answer is not uniquely supported by the cited evidence.
- The evidence quote is paraphrased rather than verbatim.
- The source is not in the official source registry.
- The question asks for personalized advice, approval odds, or future policy prediction.
- The question tests more than one atomic fact without a clear comparison objective.
- The expected answer depends on uncaptured or superseded content.
- The failure mode does not explain what system weakness the question exposes.

## Validation

Run:

```powershell
uv run python -m src.evaluation.cli
```

The validator checks:

- JSONL syntax and object shape
- Required fields and controlled values
- Sequential, unique `qNNN` and `cNNN` identifiers
- Valid source IDs
- Non-empty source mappings for factual questions
- Review fields for approved and rejected candidates
- Duplicate question text across candidate and seed files
