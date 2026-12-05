from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .chunker import chunk_document
from .extractor import extract_html
from .fetcher import fetch_page
from .models import FetchResponse, IngestedDocument, SourceRecord
from .pdf_extractor import extract_pdf

EXTRACTION_METHOD = "custom-html-v1"
PDF_EXTRACTION_METHOD = "pdfplumber-v1"
TEXT_YIELD_WARNING_THRESHOLD = 500
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def iso_utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def document_id(source_id: str, captured_at: datetime) -> str:
    return f"{source_id}_{captured_at.strftime('%Y%m%dT%H%M%SZ')}"


def infer_publisher(final_url: str, source_name: str) -> str:
    hostname = final_url.lower()
    if "immi.homeaffairs.gov.au" in hostname:
        return "Department of Home Affairs"
    if "studyaustralia.gov.au" in hostname:
        return "Study Australia"
    if "cricos.education.gov.au" in hostname:
        return "CRICOS"
    return source_name


def infer_policy_area(source_id: str) -> str:
    value = source_id.lower()
    if value.startswith("study_australia_") or value == "cricos":
        return "study-policy"
    if "student" in value:
        return "student-visa"
    if "skillselect" in value or "occupation" in value or "skills" in value:
        return "skilled-migration"
    return "migration-policy"


def build_document(
    source: SourceRecord,
    response: FetchResponse,
    captured_at: datetime,
) -> IngestedDocument:
    if source.local_path and "application/pdf" in response.content_type.lower():
        return _build_pdf_document(source, response, captured_at)

    raw_html = response.body.decode("utf-8", errors="replace")
    page_title, text = extract_html(raw_html)

    quality_flags: list[str] = []
    if not page_title:
        quality_flags.append("missing_title")
    if len(text) < TEXT_YIELD_WARNING_THRESHOLD:
        quality_flags.append("low_text_yield")
    if "text/html" not in response.content_type.lower():
        quality_flags.append("non_html_content")

    return IngestedDocument(
        document_id=document_id(source.source_id, captured_at),
        source_id=source.source_id,
        source_url=source.source_url,
        final_url=response.final_url,
        publisher=infer_publisher(response.final_url, source.source_name),
        page_title=page_title,
        source_type=source.source_type,
        jurisdiction="Australia",
        policy_area=infer_policy_area(source.source_id),
        language="en-AU",
        captured_at=iso_utc(captured_at),
        fetched_at=iso_utc(captured_at),
        last_verified_at=iso_utc(captured_at),
        http_status=response.status_code,
        content_type=response.content_type.split(";", 1)[0].strip(),
        source_sha256=sha256_text(raw_html),
        text_sha256=sha256_text(text),
        extraction_method=EXTRACTION_METHOD,
        source_priority=source.priority,
        page_count=1,
        quality_flags=quality_flags,
        raw_html=raw_html,
        text=text,
    )


def _build_pdf_document(
    source: SourceRecord,
    response: FetchResponse,
    captured_at: datetime,
) -> IngestedDocument:
    pdf_path = PROJECT_ROOT / source.local_path
    page_title, text, page_count = extract_pdf(pdf_path)

    quality_flags: list[str] = []
    if not page_title:
        page_title = source.source_name
        quality_flags.append("pdf_metadata_missing_title")
    if len(text) < TEXT_YIELD_WARNING_THRESHOLD:
        quality_flags.append("low_text_yield")

    return IngestedDocument(
        document_id=document_id(source.source_id, captured_at),
        source_id=source.source_id,
        source_url=source.source_url,
        final_url=response.final_url,
        publisher=infer_publisher(response.final_url, source.source_name),
        page_title=page_title,
        source_type=source.source_type,
        jurisdiction="Australia",
        policy_area=infer_policy_area(source.source_id),
        language="en-AU",
        captured_at=iso_utc(captured_at),
        fetched_at=iso_utc(captured_at),
        last_verified_at=iso_utc(captured_at),
        http_status=response.status_code,
        content_type=response.content_type.split(";", 1)[0].strip(),
        source_sha256=hashlib.sha256(response.body).hexdigest(),
        text_sha256=sha256_text(text),
        extraction_method=PDF_EXTRACTION_METHOD,
        source_priority=source.priority,
        page_count=page_count,
        quality_flags=quality_flags,
        text=text,
    )


def run_ingestion(
    sources: Sequence[SourceRecord],
    output_dir: Path,
    fetch_page: Callable[[str], FetchResponse] = fetch_page,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Fetch, extract, and persist a set of source pages."""
    captured_at = now or datetime.now(UTC)
    raw_dir = output_dir / "raw"
    text_dir = output_dir / "text"
    raw_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)

    metadata_path = output_dir / "metadata.jsonl"
    chunks_path = output_dir / "chunks.jsonl"
    documents: list[dict[str, Any]] = []
    chunks: list[dict[str, Any]] = []

    for source in sources:
        response = (
            FetchResponse(
                final_url=source.source_url,
                status_code=200,
                content_type="application/pdf",
                body=(PROJECT_ROOT / source.local_path).read_bytes(),
            )
            if source.local_path
            else fetch_page(source.source_url)
        )
        document = build_document(source, response, captured_at)
        raw_suffix = ".pdf" if source.local_path else ".html"
        raw_path = raw_dir / f"{document.document_id}{raw_suffix}"
        text_path = text_dir / f"{document.document_id}.txt"
        if source.local_path:
            raw_path.write_bytes(response.body)
        else:
            raw_path.write_text(document.raw_html, encoding="utf-8")
        text_path.write_text(document.text, encoding="utf-8")
        documents.append(document.metadata())
        chunks.extend(asdict(chunk) for chunk in chunk_document(document))

    metadata_path.write_text(
        "".join(f"{json.dumps(document, ensure_ascii=False, sort_keys=True)}\n" for document in documents),
        encoding="utf-8",
    )
    chunks_path.write_text(
        "".join(f"{json.dumps(chunk, ensure_ascii=False, sort_keys=True)}\n" for chunk in chunks),
        encoding="utf-8",
    )
    return documents
