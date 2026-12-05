from __future__ import annotations

import html
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.ingestion.extractor import extract_html
from src.ingestion.models import FetchResponse, SourceRecord
from src.ingestion.pdf_extractor import extract_pdf
from src.ingestion.service import build_document, run_ingestion

FIXED_NOW = datetime(2026, 12, 4, 12, 0, 0, tzinfo=UTC)


def make_source(source_id: str = "home_affairs_visa_listing") -> SourceRecord:
    return SourceRecord(
        source_id=source_id,
        source_name="Home Affairs visa listing",
        source_url="https://example.gov.au/visa-listing",
        source_type="federal",
        priority="high",
        why_this_source="Primary official index for visa subclasses",
    )


def make_html(body: str = "The visa listing explains the available subclasses in detail.") -> str:
    return f"""
    <!doctype html>
    <html>
      <head><title>Visa listing</title></head>
      <body>
        <nav>Navigation</nav>
        <header>Header</header>
        <main>
          <h1>Visa listing</h1>
          <p>{body}</p>
        </main>
        <footer>Footer</footer>
        <script>console.log('ignored')</script>
      </body>
    </html>
    """


def test_extract_html_returns_title_and_body() -> None:
    title, text = extract_html(make_html())

    assert title == "Visa listing"
    assert "The visa listing explains the available subclasses in detail." in text
    assert "Navigation" not in text
    assert "Footer" not in text
    assert "console.log" not in text


def test_build_document_contains_required_metadata() -> None:
    source = make_source("home_affairs_occupation_lists")
    response = FetchResponse(
        final_url="https://immi.homeaffairs.gov.au/visas/working-in-australia/skill-occupation-list",
        status_code=200,
        content_type="text/html; charset=utf-8",
        body=make_html("SkillSelect manages expressions of interest for skilled migration.").encode("utf-8"),
    )

    document = build_document(source, response, FIXED_NOW)

    assert document.document_id == "home_affairs_occupation_lists_20261204T120000Z"
    assert document.source_id == source.source_id
    assert document.final_url == response.final_url
    assert document.publisher == "Department of Home Affairs"
    assert document.policy_area == "skilled-migration"
    assert document.language == "en-AU"
    assert document.http_status == 200
    assert document.content_type == "text/html"
    assert document.extraction_method == "custom-html-v1"
    assert len(document.source_sha256) == 64
    assert len(document.text_sha256) == 64
    assert document.captured_at == "2026-12-04T12:00:00Z"


def test_run_ingestion_writes_three_page_artifacts(tmp_path: Path) -> None:
    sources = [
        make_source("home_affairs_189_points_tested"),
        make_source("home_affairs_190"),
        make_source("home_affairs_491"),
    ]
    html = make_html("This page contains enough official policy text to avoid a low-text warning.")
    responses = {
        source.source_url: FetchResponse(source.source_url, 200, "text/html", html.encode("utf-8"))
        for source in sources
    }

    def fake_fetch(url: str) -> FetchResponse:
        return responses[url]

    documents = run_ingestion(sources, tmp_path, fetch_page=fake_fetch, now=FIXED_NOW)

    assert len(documents) == 3
    assert (tmp_path / "raw" / "home_affairs_189_points_tested_20261204T120000Z.html").exists()
    assert (tmp_path / "text" / "home_affairs_190_20261204T120000Z.txt").exists()
    metadata_path = tmp_path / "metadata.jsonl"
    assert metadata_path.exists()
    chunks_path = tmp_path / "chunks.jsonl"
    assert chunks_path.exists()
    chunk_records = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines()]
    assert len(chunk_records) == 3
    assert all(chunk["chunk_method"] == "structure-aware-v1" for chunk in chunk_records)
    assert all(chunk["source_url"] for chunk in chunk_records)
    assert all(chunk["page_title"] for chunk in chunk_records)
    assert all(chunk["captured_at"] for chunk in chunk_records)
    assert len(metadata_path.read_text(encoding="utf-8").splitlines()) == 3
    assert all(document["http_status"] == 200 for document in documents)


def test_extract_pdf_returns_title_text_and_page_count() -> None:
    title, text, page_count = extract_pdf(Path("data/documents/F2026L01607.pdf"))

    assert title == ""
    assert page_count == 10
    normalized_text = " ".join(text.split())
    assert "Migration Amendment (Onshore Application Charge and Other Measures) Regulations 2026" in normalized_text
    assert "28 November 2026" in text


def test_run_ingestion_writes_pdf_artifacts(tmp_path: Path) -> None:
    source = replace(
        make_source("legislation_f2026l01607"),
        source_name="F2026L01607 Migration Amendment Onshore Application Charge and Other Measures Regulations 2026",
        source_url="https://www.legislation.gov.au/F2026L01607/asmade/text",
        source_type="legislation",
        local_path="data/documents/F2026L01607.pdf",
    )

    documents = run_ingestion([source], tmp_path, now=FIXED_NOW)

    assert len(documents) == 1
    document = documents[0]
    assert document["content_type"] == "application/pdf"
    assert document["page_title"] == (
        "F2026L01607 Migration Amendment Onshore Application Charge and Other Measures Regulations 2026"
    )
    assert document["quality_flags"] == ["pdf_metadata_missing_title"]
    assert document["extraction_method"] == "pdfplumber-v1"
    assert document["page_count"] == 10
    assert len(document["source_sha256"]) == 64
    assert (tmp_path / "raw" / "legislation_f2026l01607_20261204T120000Z.pdf").exists()
    assert (tmp_path / "text" / "legislation_f2026l01607_20261204T120000Z.txt").exists()
    assert (tmp_path / "chunks.jsonl").exists()


@pytest.mark.parametrize(
    ("source_id", "expected_area"),
    [
        ("home_affairs_student_500", "student-visa"),
        ("home_affairs_occupation_lists", "skilled-migration"),
        ("study_australia_student_visa", "study-policy"),
        ("cricos", "study-policy"),
    ],
)
def test_policy_area_inference(source_id: str, expected_area: str) -> None:
    response = FetchResponse("https://example.gov.au", 200, "text/html", make_html().encode("utf-8"))
    document = build_document(make_source(source_id), response, FIXED_NOW)

    assert document.policy_area == expected_area


def test_extract_html_reads_hidden_page_schema_json() -> None:
    schema = {
        "title": "Points-tested stream",
        "visaSubclassHeading": "Skilled Independent visa (subclass 189)",
        "description": "This visa lets invited workers live and work permanently anywhere in Australia.",
        "applicant": {
            "overview": {"notes": "<ul><li>have a suitable skills assessment</li><li>satisfy the points test</li></ul>"}
        },
    }
    page_html = f"""
    <!doctype html>
    <html>
      <head><title></title></head>
      <body>
        <input type="hidden" name="ctl00$PlaceHolderMain$PageSchemaHiddenField$Input" value="{html.escape(json.dumps(schema), quote=True)}" />
      </body>
    </html>
    """

    title, text = extract_html(page_html)

    assert title == "Skilled Independent visa (subclass 189) - Points-tested stream"
    assert "Skilled Independent visa (subclass 189)" in text
    assert "This visa lets invited workers live and work permanently anywhere in Australia." in text
    assert "have a suitable skills assessment" in text
    assert "satisfy the points test" in text


def test_extract_html_preserves_hidden_record_boundaries() -> None:
    schema = {
        "tiles": [
            {"title": "Study", "description": "Study, train or accompany a young student."},
            {"title": "Work", "description": "Skilled and sponsored work options."},
        ]
    }
    page_html = f"""
    <!doctype html>
    <html>
      <head><title>Visa finder</title></head>
      <body>
        <input type="hidden" name="PageSchemaHiddenField" value="{html.escape(json.dumps(schema), quote=True)}" />
      </body>
    </html>
    """

    _, text = extract_html(page_html)

    assert "Study\nStudy, train or accompany a young student." in text
    assert "\n\n\nWork\nSkilled and sponsored work options." in text
