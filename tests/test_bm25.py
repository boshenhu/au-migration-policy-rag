from __future__ import annotations

import json
from pathlib import Path

from src.retrieval.bm25 import BM25Index, tokenize
from src.retrieval.evaluate import evaluate_bm25


def test_tokenize_preserves_policy_identifiers() -> None:
    assert tokenize("Subregulation 2.12C(10) charge is $1,500") == [
        "subregulation",
        "2",
        "12c",
        "10",
        "charge",
        "is",
        "$1",
        "500",
    ]


def test_bm25_ranks_identifier_chunk_first() -> None:
    chunks = [
        {"chunk_id": "condition", "text": "Condition 8503 prevents further applications."},
        {"chunk_id": "subregulation", "text": "Subregulation 2.12C(10) explains the onshore application charge."},
    ]

    hits = BM25Index(chunks).search("What does subregulation 2.12C(10) explain?", top_k=2)

    assert hits[0].chunk_id == "subregulation"
    assert hits[0].score > hits[1].score


def test_evaluate_bm25_reports_evidence_rank(tmp_path: Path) -> None:
    chunks_path = tmp_path / "chunks.jsonl"
    candidates_path = tmp_path / "candidates.jsonl"
    output_path = tmp_path / "report.jsonl"
    chunks = [
        {"chunk_id": "c0001", "text": "The amendments made by Parts 1 and 2 apply to visa applications."},
        {"chunk_id": "c0002", "text": "Unrelated policy text."},
    ]
    candidates = [
        {
            "candidate_id": "c001",
            "question": "When do Parts 1 and 2 apply?",
            "evidence_quote": "The amendments made by Parts 1 and 2 apply to visa applications.",
        }
    ]
    chunks_path.write_text("".join(f"{json.dumps(chunk)}\n" for chunk in chunks), encoding="utf-8")
    candidates_path.write_text("".join(f"{json.dumps(candidate)}\n" for candidate in candidates), encoding="utf-8")

    rows = evaluate_bm25(chunks_path, candidates_path, output_path, top_k=1)

    assert rows[0]["expected_chunk_id"] == "c0001"
    assert rows[0]["evidence_rank"] == 1
    assert rows[0]["hit"] is True
    assert output_path.exists()
