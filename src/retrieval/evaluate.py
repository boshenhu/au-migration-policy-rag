from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .bm25 import BM25Index, tokenize

EVIDENCE_TOKEN_OVERLAP_THRESHOLD = 0.8


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise ValueError(f"Input file does not exist: {path}")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def locate_evidence_chunk(evidence_quote: str, chunks: list[dict[str, Any]]) -> str:
    evidence_terms = set(tokenize(evidence_quote))
    if not evidence_terms:
        raise ValueError("Evidence quote contains no indexable tokens")

    best_chunk_id = ""
    best_overlap = 0.0
    for chunk in chunks:
        overlap = len(evidence_terms & set(tokenize(str(chunk.get("text", ""))))) / len(evidence_terms)
        if overlap > best_overlap:
            best_overlap = overlap
            best_chunk_id = str(chunk.get("chunk_id", ""))

    if best_overlap < EVIDENCE_TOKEN_OVERLAP_THRESHOLD:
        raise ValueError(f"Evidence chunk not found; best token overlap is {best_overlap:.2f}")
    return best_chunk_id


def evaluate_bm25(
    chunks_path: Path,
    candidates_path: Path,
    output_path: Path,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    chunks = read_jsonl(chunks_path)
    candidates = read_jsonl(candidates_path)
    index = BM25Index(chunks)

    rows: list[dict[str, Any]] = []
    for candidate in candidates:
        question = str(candidate["question"])
        hits = index.search(question, top_k=top_k)
        expected_chunk_id = locate_evidence_chunk(str(candidate["evidence_quote"]), chunks)
        evidence_rank = next((hit.rank for hit in hits if hit.chunk_id == expected_chunk_id), None)
        rows.append(
            {
                "candidate_id": candidate["candidate_id"],
                "question": question,
                "expected_chunk_id": expected_chunk_id,
                "top_k": top_k,
                "evidence_rank": evidence_rank,
                "hit": evidence_rank is not None,
                "hits": [
                    {
                        "rank": hit.rank,
                        "score": round(hit.score, 6),
                        "chunk_id": hit.chunk_id,
                        "text": hit.text,
                    }
                    for hit in hits
                ],
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "".join(f"{json.dumps(row, ensure_ascii=False, sort_keys=True)}\n" for row in rows),
        encoding="utf-8",
    )
    return rows
