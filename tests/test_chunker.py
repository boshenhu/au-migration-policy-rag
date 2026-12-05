from __future__ import annotations

from datetime import UTC, datetime
from itertools import pairwise

from src.ingestion.chunker import chunk_document, chunk_text
from src.ingestion.models import FetchResponse, SourceRecord
from src.ingestion.service import build_document

FIXED_NOW = datetime(2026, 12, 4, 12, 0, 0, tzinfo=UTC)


def test_chunk_text_stays_within_max_size_and_preserves_offsets() -> None:
    text = '\n'.join(f'Policy point {index} is supported by the official source.' for index in range(20))

    chunks = chunk_text(text, target_size=50, max_size=100, overlap_size=20)

    assert chunks
    assert all(chunk.char_end - chunk.char_start <= 100 for chunk in chunks)
    assert all(chunk.text == text[chunk.char_start:chunk.char_end] for chunk in chunks)
    assert all(chunk.text for chunk in chunks)


def test_chunk_text_uses_sentence_level_overlap() -> None:
    text = (
        'The first sentence contains official policy context.\n'
        'The second sentence explains one requirement.\n'
        'The third sentence explains another requirement.\n'
        'The final sentence closes the section.'
    )

    chunks = chunk_text(text, target_size=30, max_size=150, overlap_size=55)

    assert len(chunks) >= 2
    assert any(later.char_start < earlier.char_end for earlier, later in pairwise(chunks))
    assert all(chunk.text.endswith(('.', '?', '!')) for chunk in chunks[:-1])


def test_chunk_text_closes_chunks_at_target_before_max() -> None:
    text = '\n'.join(f'Official policy sentence {index} explains one requirement.' for index in range(10))

    chunks = chunk_text(text, target_size=60, max_size=200, overlap_size=0)

    assert len(chunks) > 1
    assert all(chunk.char_end - chunk.char_start <= 110 for chunk in chunks)


def test_chunk_text_does_not_emit_overlap_only_chunks() -> None:
    first_sentence = 'A' * 35 + '.'
    overlap_sentence = 'B' * 12 + '.'
    oversized_sentence = 'C' * 79 + '.'
    text = f'{first_sentence} {overlap_sentence} {oversized_sentence}'

    chunks = chunk_text(text, target_size=40, max_size=80, overlap_size=20)

    assert [chunk.text for chunk in chunks] == [
        f'{first_sentence} {overlap_sentence}',
        oversized_sentence,
    ]


def test_chunk_text_does_not_merge_or_overlap_sections() -> None:
    text = (
        'Study\nStudy, train or accompany a young student.\n\n\n'
        'Work\nShort and long term, skilled and sponsored work.'
    )

    chunks = chunk_text(text, target_size=10, max_size=200, overlap_size=100)

    assert [chunk.text for chunk in chunks] == [
        'Study\nStudy, train or accompany a young student.',
        'Work\nShort and long term, skilled and sponsored work.',
    ]


def test_chunk_text_splits_pathologically_long_sentences() -> None:
    text = 'A' * 250 + '.'

    chunks = chunk_text(text, target_size=80, max_size=100, overlap_size=20)

    assert [chunk.text for chunk in chunks] == ['A' * 100, 'A' * 100, 'A' * 50 + '.']


def test_chunk_document_adds_stable_traceability_metadata() -> None:
    source = SourceRecord(
        source_id='home_affairs_occupation_lists',
        source_name='Occupation lists',
        source_url='https://example.gov.au/skill-occupation-list',
        source_type='federal',
        priority='high',
        why_this_source='Primary official source',
    )
    response = FetchResponse(
        final_url='https://example.gov.au/skill-occupation-list',
        status_code=200,
        content_type='text/html',
        body=b'<html><head><title>Occupation lists</title></head><body><main><h1>Occupation lists</h1><p>Official policy text.</p></main></body></html>',
    )
    document = build_document(source, response, FIXED_NOW)

    chunks = chunk_document(document, target_size=20, max_size=50, overlap_size=10)

    assert len(chunks) == 1
    assert chunks[0].chunk_id == 'home_affairs_occupation_lists_20261204T120000Z_c0001'
    assert chunks[0].chunk_index == 0
    assert chunks[0].document_id == document.document_id
    assert chunks[0].source_id == source.source_id
    assert chunks[0].source_url == source.source_url
    assert chunks[0].page_title == 'Occupation lists'
    assert chunks[0].captured_at == document.captured_at
    assert chunks[0].text == 'Occupation lists\nOfficial policy text.'
    assert chunks[0].chunk_schema_version == 'v1'
