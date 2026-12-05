from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.evaluation.golden import validate_golden_files

SOURCE_CSV = "source_id,source_name,source_url\nofficial_source,Official Source,https://example.gov.au\n"


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def make_seed_row() -> dict[str, Any]:
    return {
        "question_id": "q001",
        "category": "visa-policy",
        "question": "What is the official visa category?",
        "expected_answer_shape": "Definition with citation",
        "expected_sources": ["official_source"],
        "expected_answer": "The official page defines the visa category.",
        "must_refuse": False,
    }


def make_candidate_row(**overrides: Any) -> dict[str, Any]:
    row = {
        "candidate_id": "c001",
        "status": "draft",
        "category": "visa-policy",
        "question": "Which condition applies to the official visa category?",
        "expected_answer": "The official condition applies to the category.",
        "expected_sources": ["official_source"],
        "failure_mode": "near-number-confusion",
        "evidence_quote": "The condition applies to this visa category.",
        "evidence_location": "Eligibility section",
    }
    row.update(overrides)
    return row


def prepare_files(tmp_path: Path, seed_rows: list[dict[str, Any]], candidate_rows: list[dict[str, Any]]) -> tuple[Path, Path, Path]:
    sources_path = tmp_path / "seed_sources.csv"
    seed_path = tmp_path / "golden_questions.seed.jsonl"
    candidates_path = tmp_path / "golden_questions.candidates.jsonl"
    sources_path.write_text(SOURCE_CSV, encoding="utf-8")
    write_jsonl(seed_path, seed_rows)
    write_jsonl(candidates_path, candidate_rows)
    return sources_path, seed_path, candidates_path


def test_valid_seed_and_candidate_contracts(tmp_path: Path) -> None:
    sources_path, seed_path, candidates_path = prepare_files(
        tmp_path,
        [make_seed_row()],
        [
            make_candidate_row(
                status="approved",
                evidence_document_id="official_source_20261205T000000Z",
                reviewer="HB",
                verified_at="2026-12-05T00:00:00Z",
            )
        ],
    )

    errors = validate_golden_files(seed_path, candidates_path, sources_path)

    assert errors == []


def test_seed_ids_may_contain_gaps_but_must_ascending(tmp_path: Path) -> None:
    second_row = make_seed_row()
    second_row.update(
        {
            "question_id": "q003",
            "question": "What official condition applies to the visa category?",
        }
    )
    sources_path, seed_path, candidates_path = prepare_files(
        tmp_path,
        [make_seed_row(), second_row],
        [],
    )

    errors = validate_golden_files(seed_path, candidates_path, sources_path)

    assert errors == []


def test_candidate_cannot_be_approved_without_review_and_document_lock(tmp_path: Path) -> None:
    sources_path, seed_path, candidates_path = prepare_files(
        tmp_path,
        [make_seed_row()],
        [make_candidate_row(status="approved")],
    )

    errors = validate_golden_files(seed_path, candidates_path, sources_path)

    assert any("require `evidence_document_id`" in error for error in errors)
    assert any("require `reviewer`" in error for error in errors)
    assert any("require `verified_at`" in error for error in errors)


def test_candidate_rejects_unknown_source_and_duplicate_question(tmp_path: Path) -> None:
    sources_path, seed_path, candidates_path = prepare_files(
        tmp_path,
        [make_seed_row()],
        [make_candidate_row(expected_sources=["missing_source"], question="What is the official visa category?")],
    )

    errors = validate_golden_files(seed_path, candidates_path, sources_path)

    assert any("unknown source_id `missing_source`" in error for error in errors)
    assert any("question already exists in the active seed set" in error for error in errors)


def test_seed_requires_sources_for_factual_questions_but_not_refusals(tmp_path: Path) -> None:
    refusal_row = make_seed_row()
    refusal_row.update(
        {
            "question_id": "q002",
            "question": "Which visa should I choose?",
            "expected_sources": [],
            "expected_answer": "Refuse personalized advice and point to official guidance.",
            "must_refuse": True,
        }
    )
    factual_row = make_seed_row()
    factual_row["expected_sources"] = []
    sources_path, seed_path, candidates_path = prepare_files(
        tmp_path,
        [factual_row, refusal_row],
        [],
    )

    errors = validate_golden_files(seed_path, candidates_path, sources_path)

    assert any("factual questions must declare at least one expected source" in error for error in errors)
    assert not any("refusal questions must not declare expected sources" in error for error in errors)
