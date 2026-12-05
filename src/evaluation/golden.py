from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

SEED_REQUIRED_FIELDS = (
    "question_id",
    "category",
    "question",
    "expected_answer_shape",
    "expected_sources",
    "expected_answer",
    "must_refuse",
)
CANDIDATE_REQUIRED_FIELDS = (
    "candidate_id",
    "status",
    "category",
    "question",
    "expected_answer",
    "expected_sources",
    "failure_mode",
    "evidence_quote",
    "evidence_location",
)
CANDIDATE_STATUSES = {"draft", "evidence-locked", "approved", "rejected"}
FAILURE_MODES = {
    "near-number-confusion",
    "temporal-drift",
    "exemption-boundary",
    "cross-section-reasoning",
    "table-accuracy",
    "citation-traceability",
    "source-authority",
    "calculation",
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []

    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise TypeError(f"{path}:{line_number}: each JSONL row must be an object")
        rows.append(row)
    return rows


def load_source_ids(path: Path) -> set[str]:
    if not path.exists():
        raise ValueError(f"Source registry does not exist: {path}")

    source_ids: set[str] = set()
    with path.open(encoding="utf-8", newline="") as source_file:
        for row in csv.DictReader(source_file):
            source_id = row.get("source_id")
            if source_id:
                source_ids.add(source_id)
    return source_ids


def validate_golden_files(
    seed_path: Path,
    candidates_path: Path,
    sources_path: Path,
) -> list[str]:
    errors: list[str] = []
    source_ids = load_source_ids(sources_path)
    seed_rows = read_jsonl(seed_path)
    candidate_rows = read_jsonl(candidates_path)

    errors.extend(validate_seed(seed_rows, source_ids, seed_path))
    errors.extend(validate_candidates(candidate_rows, source_ids, seed_rows, candidates_path))
    return errors


def validate_seed(rows: list[dict[str, Any]], source_ids: set[str], path: Path) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_questions: set[str] = set()

    if not rows:
        return [f"{path}: seed set must not be empty"]

    for line_number, row in enumerate(rows, start=1):
        prefix = f"{path}:{line_number}"
        for field in SEED_REQUIRED_FIELDS:
            if field not in row:
                errors.append(f"{prefix}: missing required field `{field}`")

        question_id = row.get("question_id")
        if not isinstance(question_id, str) or not re.fullmatch(r"q\d{3,}", question_id):
            errors.append(f"{prefix}: `question_id` must match `qNNN` or later")
        elif question_id in seen_ids:
            errors.append(f"{prefix}: duplicate `question_id` `{question_id}`")
        else:
            seen_ids.add(question_id)

        for field in ("category", "question", "expected_answer_shape", "expected_answer"):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}: `{field}` must be a non-empty string")

        question = row.get("question")
        normalized_question = normalize_text(question) if isinstance(question, str) else None
        if normalized_question is None:
            pass
        elif normalized_question in seen_questions:
            errors.append(f"{prefix}: duplicate seed question text")
        else:
            seen_questions.add(normalized_question)

        must_refuse = row.get("must_refuse")
        if not isinstance(must_refuse, bool):
            errors.append(f"{prefix}: `must_refuse` must be boolean")

        expected_sources = row.get("expected_sources")
        if not isinstance(expected_sources, list) or not all(isinstance(value, str) for value in expected_sources):
            errors.append(f"{prefix}: `expected_sources` must be an array of strings")
            continue

        if must_refuse and expected_sources:
            errors.append(f"{prefix}: refusal questions must not declare expected sources")
        if must_refuse is False and not expected_sources:
            errors.append(f"{prefix}: factual questions must declare at least one expected source")
        for source_id in expected_sources:
            if source_id not in source_ids:
                errors.append(f"{prefix}: unknown source_id `{source_id}`")

    actual_ids = [row.get("question_id") for row in rows]
    valid_ids = all(
        isinstance(question_id, str) and re.fullmatch(r"q\d{3,}", question_id)
        for question_id in actual_ids
    )
    if valid_ids and actual_ids != sorted(actual_ids, key=lambda question_id: int(question_id[1:])):
        errors.append(f"{path}: `question_id` values must be unique and ascending; gaps are allowed")

    return errors


def validate_candidates(
    rows: list[dict[str, Any]],
    source_ids: set[str],
    seed_rows: list[dict[str, Any]],
    path: Path,
) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    seed_questions = {
        normalize_text(row["question"])
        for row in seed_rows
        if isinstance(row.get("question"), str) and row.get("question").strip()
    }

    for line_number, row in enumerate(rows, start=1):
        prefix = f"{path}:{line_number}"
        for field in CANDIDATE_REQUIRED_FIELDS:
            if field not in row:
                errors.append(f"{prefix}: missing required field `{field}`")

        candidate_id = row.get("candidate_id")
        if not isinstance(candidate_id, str) or not re.fullmatch(r"c\d{3,}", candidate_id):
            errors.append(f"{prefix}: `candidate_id` must match `cNNN` or later")
        elif candidate_id in seen_ids:
            errors.append(f"{prefix}: duplicate `candidate_id` `{candidate_id}`")
        else:
            seen_ids.add(candidate_id)

        status = row.get("status")
        if status not in CANDIDATE_STATUSES:
            errors.append(f"{prefix}: `status` must be one of {sorted(CANDIDATE_STATUSES)}")

        for field in ("category", "question", "expected_answer", "evidence_quote", "evidence_location"):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}: `{field}` must be a non-empty string")

        question = row.get("question")
        if isinstance(question, str):
            normalized_question = normalize_text(question)
            if normalized_question in seed_questions:
                errors.append(f"{prefix}: question already exists in the active seed set")

        evidence_quote = row.get("evidence_quote")
        if isinstance(evidence_quote, str) and evidence_quote.strip() and not 10 <= len(evidence_quote.strip()) <= 600:
            errors.append(f"{prefix}: `evidence_quote` must contain 10-600 characters")

        failure_mode = row.get("failure_mode")
        if failure_mode not in FAILURE_MODES:
            errors.append(f"{prefix}: `failure_mode` must be one of {sorted(FAILURE_MODES)}")

        expected_sources = row.get("expected_sources")
        if not isinstance(expected_sources, list) or not expected_sources:
            errors.append(f"{prefix}: factual candidates must declare at least one expected source")
            continue
        if not all(isinstance(value, str) and value for value in expected_sources):
            errors.append(f"{prefix}: `expected_sources` must be a non-empty array of strings")
            continue
        for source_id in expected_sources:
            if source_id not in source_ids:
                errors.append(f"{prefix}: unknown source_id `{source_id}`")

        if status in {"evidence-locked", "approved"} and not isinstance(row.get("evidence_document_id"), str):
            errors.append(f"{prefix}: `{status}` candidates require `evidence_document_id`")

        if status in {"approved", "rejected"}:
            for field in ("reviewer", "verified_at"):
                if not isinstance(row.get(field), str) or not row.get(field, "").strip():
                    errors.append(f"{prefix}: `{status}` candidates require `{field}`")
            verified_at = row.get("verified_at")
            if isinstance(verified_at, str) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", verified_at):
                errors.append(f"{prefix}: `verified_at` must be an ISO-8601 UTC timestamp")
            if status == "rejected" and not isinstance(row.get("review_notes"), str):
                errors.append(f"{prefix}: rejected candidates require `review_notes`")

    expected_ids = [f"c{number:03d}" for number in range(1, len(rows) + 1)]
    actual_ids = [row.get("candidate_id") for row in rows]
    if rows and actual_ids != expected_ids:
        errors.append(f"{path}: `candidate_id` values must be sequential from c001 with no gaps")

    return errors


def normalize_text(value: str) -> str:
    return " ".join(value.casefold().split())
