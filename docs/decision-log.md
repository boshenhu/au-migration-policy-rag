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
