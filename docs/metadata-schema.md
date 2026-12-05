# Metadata Schema

## Scope

This schema defines the metadata contract for source pages, extracted documents, and retrieval chunks. It is the backbone of citation, traceability, and temporal correctness in this project.

## Source selection

A source is eligible only if it meets all of the following:

- It is an official Australian government source or an officially recognised register.
- It is directly relevant to migration, skilled occupation, SkillSelect, student policy, CRICOS, or related education policy.
- It has a stable or semi-stable canonical URL.
- It can be captured with a timestamp and archived for reproducibility.

Non-government forums, agent blogs, news articles, and social media posts are not eligible for the core corpus.

## Document metadata

Every ingested page must store:

| Field | Required | Description |
| --- | --- | --- |
| `document_id` | yes | Stable internal identifier for the captured page. |
| `source_id` | yes | Identifier from `data/seed_sources.csv`. |
| `source_url` | yes | Original seed URL used to initiate the crawl. |
| `final_url` | yes | URL after redirects, used for the actual capture. |
| `canonical_url` | no | Canonical URL if declared by the source page. |
| `publisher` | yes | Official publisher, such as `Department of Home Affairs` or `Study Australia`. |
| `page_title` | yes | Human-readable page title at capture time. |
| `source_type` | yes | `federal`, `national`, or `register`. |
| `jurisdiction` | yes | `Australia`, a state or territory, or `not-applicable`. |
| `policy_area` | yes | Primary policy domain for the page. |
| `language` | yes | ISO language code, normally `en-AU`. |
| `captured_at` | yes | UTC timestamp when the page was fetched. |
| `fetched_at` | yes | UTC timestamp of the retrieval operation. |
| `last_verified_at` | yes | UTC timestamp when the capture was last checked against the live page. |
| `http_status` | yes | HTTP status code returned by the fetch. |
| `content_type` | yes | Response content type. |
| `source_sha256` | yes | SHA-256 hash of the raw source capture. |
| `text_sha256` | yes | SHA-256 hash of the extracted text. |
| `extraction_method` | yes | Extractor used, such as `trafilatura` or `custom-html-v1`. |
| `page_count` | yes | Number of extracted pages; `1` for single-page HTML and the PDF page count for PDFs. |
| `publication_date` | no | Date shown on the page, if present. |
| `effective_from` | no | Policy effective date, if explicitly stated. |
| `effective_to` | no | Policy end or replacement date, if explicitly stated. |
| `version_label` | no | Human-readable source version, if available. |
| `revision_id` | no | Internal revision identifier for repeated captures. |
| `license` | no | License or reuse terms shown by the source. |
| `access_rights` | no | Public, restricted, or login-only access state. |
| `source_priority` | yes | `high`, `medium`, or `low`, matching the seed CSV. |
| `quality_flags` | yes | Array of quality warnings such as `table_heavy`, `dynamic_content`, `low_text_yield`, or `pdf_metadata_missing_title`. |

Local PDF sources additionally store `local_path` in `data/seed_sources.csv`. The path is resolved relative to the repository root, and the file is copied into the ingestion raw directory.

## Raw chunk schema

The ingestion layer writes a raw, retriever-independent chunk record. It contains enough parent-document metadata to cite the chunk and reproduce its offsets. It intentionally does not include embeddings, BM25 tokens, or retrieval-specific normalisation.

Every raw chunk must store:

| Field | Required | Description |
| --- | --- | --- |
| `chunk_id` | yes | Stable internal identifier for the chunk. |
| `document_id` | yes | Parent document identifier. |
| `source_id` | yes | Parent source identifier. |
| `source_url` | yes | Parent source URL. |
| `final_url` | yes | Parent final URL. |
| `page_title` | yes | Parent page title. |
| `publisher` | yes | Official publisher. |
| `captured_at` | yes | Parent document capture timestamp. |
| `chunk_index` | yes | Zero-based position of the chunk in the document. |
| `char_start` | yes | Start character offset in the extracted text. |
| `char_end` | yes | End character offset in the extracted text. |
| `section_path` | no | Heading path for the chunk, such as `Eligibility > Points test`. |
| `text` | yes | The chunk text used for retrieval and generation. |
| `extraction_method` | yes | Extraction method used to produce the parent text. |
| `chunk_method` | yes | Chunking method, currently `structure-aware-v1`. |
| `chunk_schema_version` | yes | Raw chunk schema version, currently `v1`. |
| `summary` | no | Optional short summary for debugging or reranking. |
| `table_context` | no | Normalised table context when the chunk contains table content. |
| `list_context` | no | List structure when the chunk is extracted from a list. |
| `policy_area` | yes | Primary policy area. |
| `jurisdiction` | yes | Jurisdiction. |
| `language` | yes | ISO language code. |
| `is_table` | yes | Boolean marker for table content. |
| `is_list` | yes | Boolean marker for list content. |
| `is_form` | yes | Boolean marker for form or application content. |
| `is_definition` | yes | Boolean marker for definitional content. |
| `has_dates` | yes | Boolean marker for date-sensitive content. |
| `extraction_confidence` | yes | Confidence score between `0` and `1`. |
| `embedder` | yes | Embedding model or method used. |
| `embedding_model` | yes | Model identifier for the vector. |
| `embedding_version` | yes | Model version or hash. |
| `bm25_tokens` | yes | Preprocessed token array used for BM25 indexing. |
| `retrieval_tags` | yes | Controlled tags used to support filtered retrieval. |
| `temporal_sensitivity` | yes | `high`, `medium`, or `low`. |
| `effective_from` | no | Policy effective date for this chunk. |
| `effective_to` | no | Policy end or replacement date for this chunk. |
| `version_label` | no | Human-readable version label for this chunk. |

## Retrieval index schema

A retrieval index record is derived from a raw chunk. It may add index-specific fields such as `embedder`, `embedding_model`, `embedding_version`, `bm25_tokens`, `retrieval_tags`, and `citation_anchor`. Those fields must remain outside the raw chunk schema so ingestion does not depend on a particular retrieval implementation.

The first retrieval implementation will define a separate BM25 record schema in `docs/retrieval-schema.md`.

## Citation contract

Every factual claim in a generated answer must cite:

- `source_url`
- `page_title`
- `captured_at`
- `chunk_id`

A claim without those four fields is considered unsupported and must not be emitted as fact.

Interpretation, summary, and comparison may be marked separately, but they still need to be traceable to one or more chunks.

## Temporal and version rules

- `captured_at` is mandatory and is not the same as the policy effective date.
- `publication_date`, `effective_from`, and `effective_to` must not be inferred from the crawl date.
- Pages with high temporal sensitivity must carry a temporal warning in the answer.
- Superseded documents remain in the corpus for audit and comparison, but must be marked as superseded.
- Conflicting captures must preserve both versions and expose the conflict to the evaluator.

## Quality gates

A retrieval or generation result fails if:

- A factual claim lacks a complete citation.
- A claim cannot be grounded in the retrieved chunks.
- A required `captured_at` or `chunk_id` is missing.
- A temporal claim uses the crawl date as the policy effective date.
- An unsafe personalized request is answered instead of refused.
- A non-official source is used as the factual basis.
- A table or list is flattened in a way that changes its meaning.

## Storage mapping

- Source seeds: `data/seed_sources.csv`
- Golden questions: `eval/golden_questions.seed.jsonl`
- Documents and chunks: PostgreSQL with `pgvector`
- Raw HTML: object storage or a local capture directory
- BM25 index: PostgreSQL full-text search or OpenSearch
- Evaluation results: JSONL reports with run IDs

## Example

```json
{
  "document_id": "home_affairs_student_500_20251202T000000Z",
  "source_id": "home_affairs_student_500",
  "source_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500",
  "final_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500",
  "publisher": "Department of Home Affairs",
  "page_title": "Student visa (subclass 500)",
  "source_type": "federal",
  "jurisdiction": "Australia",
  "policy_area": "student-visa",
  "language": "en-AU",
  "captured_at": "2025-12-02T00:00:00Z",
  "fetched_at": "2025-12-02T00:00:00Z",
  "last_verified_at": "2025-12-02T00:00:00Z",
  "http_status": 200,
  "content_type": "text/html",
  "source_sha256": "placeholder",
  "text_sha256": "placeholder",
  "extraction_method": "custom-html-v1",
  "source_priority": "high",
  "quality_flags": []
}
```
