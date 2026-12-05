# Retrieval Schema

## BM25 baseline

Version: `bm25-v1`.

The BM25 baseline indexes raw chunks from `artifacts/ingestion/chunks.jsonl`. It does not modify ingestion artifacts and does not depend on an external search engine.

### Tokenization

- Convert text to lowercase.
- Extract `[a-z0-9$]+` tokens.
- Split statutory identifiers such as `2.12C(10)` into `2`, `12c`, and `10`.
- Preserve dollar signs only when immediately followed by digits.

### Scoring

The baseline uses Okapi BM25 with:

- `k1 = 1.5`
- `b = 0.75`
- descending score, then ascending chunk index, as the tie-breaker

### Evaluation report

Each row in `artifacts/retrieval/bm25-baseline.jsonl` contains:

| Field | Description |
| --- | --- |
| `candidate_id` | Candidate question identifier. |
| `question` | Query sent to BM25. |
| `expected_chunk_id` | Chunk with the highest evidence-quote token overlap. |
| `top_k` | Number of retrieved chunks. |
| `evidence_rank` | Rank of the expected chunk, or `null` if not retrieved. |
| `hit` | Whether the expected chunk is in the top-k results. |
| `hits` | Ranked retrieved chunks with scores and text. |

The expected chunk is located by comparing the evidence quote with each chunk using unique-token overlap. A candidate is only evaluated when the best overlap is at least `0.8`.
