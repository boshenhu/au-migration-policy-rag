# Decision Log

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-02 | English-first repository | Keeps the repo portfolio-ready and avoids mixed-language code or docs |
| 2026-12-02 | Official sources only | Reduces hallucination and keeps the corpus auditable |
| 2026-12-02 | 30 pages for the first vertical slice | Uses the upper end of the agreed range to cover visa, occupation, SkillSelect, study, CRICOS, and temporal policy |
| 2026-12-02 | 50 golden questions for evaluation | Provides enough coverage to compare baselines without slowing the first build |
| 2026-12-02 | No personalized advice | Keeps the project within a research assistant boundary |
| 2026-12-03 | Golden set schema v2 with `expected_answer` and `must_refuse` | Makes the eval set semantically reviewable and explicitly encodes refusal cases |
| 2026-12-04 | Extract Home Affairs hidden page-schema fields | Official pages store substantial policy content in hidden inputs, so visible HTML alone is not enough |
| 2026-12-04 | Structure-aware deterministic chunking | Preserves section and record boundaries before applying size limits, so unrelated policy objects are not merged |
| 2026-12-04 | Separate raw chunk and retrieval index schemas | Keeps ingestion retriever-independent while allowing BM25 and vector indexes to add implementation-specific fields |
| 2026-12-05 | Evidence-first golden question candidates | Uses verbatim evidence, controlled failure modes, and human review before any question enters the active evaluation set |
| 2026-12-05 | Reduce active golden set from 50 to 13 | Removes broad, low-discriminative definition questions and keeps a quality-gated control set with stable IDs |
| 2026-12-05 | Phase the evidence scope from single-document to controlled multi-source to production | Keeps early evaluation reproducible while allowing later cross-source reasoning and source-hierarchy testing |
| 2026-12-05 | Ingest local PDFs with pdfplumber | Preserves page boundaries and source-file hashes for the legislative evidence snapshot without coupling ingestion to a retrieval implementation |
| 2026-12-05 | Implement dependency-free BM25 baseline | Provides a reproducible keyword-retrieval control before adding embeddings or hybrid ranking |
