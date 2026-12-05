from __future__ import annotations

import re
from dataclasses import dataclass

from .models import IngestedDocument

SENTENCE_BOUNDARY = re.compile(r'(?<=[.!?])\s+')
TARGET_CHUNK_SIZE = 800
MAX_CHUNK_SIZE = 1200
CHUNK_OVERLAP_SIZE = 120
CHUNK_METHOD = 'structure-aware-v1'
CHUNK_SCHEMA_VERSION = 'v1'


@dataclass(frozen=True)
class _TextUnit:
    text: str
    char_start: int
    char_end: int
    starts_section: bool = False


@dataclass(frozen=True)
class TextChunk:
    char_start: int
    char_end: int
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    source_id: str
    source_url: str
    final_url: str
    publisher: str
    page_title: str
    captured_at: str
    chunk_index: int
    char_start: int
    char_end: int
    text: str
    policy_area: str
    jurisdiction: str
    language: str
    source_priority: str
    extraction_method: str
    chunk_method: str
    chunk_schema_version: str


def _split_oversized_unit(unit: _TextUnit, max_size: int) -> list[_TextUnit]:
    if len(unit.text) <= max_size:
        return [unit]

    units: list[_TextUnit] = []
    for index, start in enumerate(range(unit.char_start, unit.char_end, max_size)):
        end = min(start + max_size, unit.char_end)
        units.append(
            _TextUnit(
                unit.text[start - unit.char_start : end - unit.char_start],
                start,
                end,
                starts_section=unit.starts_section and index == 0,
            )
        )
    return units


def _sentence_units(
    paragraph: str,
    paragraph_start: int,
    max_size: int,
    starts_section: bool = False,
) -> list[_TextUnit]:
    boundaries = [match.start() for match in SENTENCE_BOUNDARY.finditer(paragraph)]
    starts = [0, *boundaries]
    ends = [*boundaries, len(paragraph)]

    units: list[_TextUnit] = []
    next_unit_starts_section = starts_section
    for segment_start, segment_end in zip(starts, ends):
        segment = paragraph[segment_start:segment_end]
        sentence = segment.strip()
        if not sentence:
            continue
        sentence_start = paragraph_start + segment_start + (len(segment) - len(segment.lstrip()))
        unit = _TextUnit(sentence, sentence_start, sentence_start + len(sentence))
        split_units = _split_oversized_unit(unit, max_size)
        for index, split_unit in enumerate(split_units):
            split_unit = _TextUnit(
                split_unit.text,
                split_unit.char_start,
                split_unit.char_end,
                starts_section=next_unit_starts_section and index == 0,
            )
            units.append(split_unit)
        if split_units:
            next_unit_starts_section = False
    return units


def _build_text_units(text: str, max_size: int) -> list[_TextUnit]:
    units: list[_TextUnit] = []
    starts_section = True
    blank_line_count = 0
    offset = 0
    for raw_line in text.splitlines(keepends=True):
        line = raw_line.strip()
        if line:
            if blank_line_count >= 2:
                starts_section = True
            blank_line_count = 0
            line_start = offset + (len(raw_line) - len(raw_line.lstrip()))
            units.extend(_sentence_units(line, line_start, max_size, starts_section=starts_section))
            starts_section = False
        else:
            blank_line_count += 1
        offset += len(raw_line)
    return units


def _build_chunk(units: list[_TextUnit], source_text: str) -> TextChunk:
    char_start = units[0].char_start
    char_end = units[-1].char_end
    return TextChunk(char_start, char_end, source_text[char_start:char_end])


def _trailing_units(units: list[_TextUnit], overlap_size: int) -> list[_TextUnit]:
    selected: list[_TextUnit] = []
    selected_length = 0
    for unit in reversed(units):
        next_length = selected_length + len(unit.text)
        if next_length > overlap_size:
            break
        selected.insert(0, unit)
        selected_length = next_length
    return selected


def chunk_text(
    text: str,
    target_size: int = TARGET_CHUNK_SIZE,
    max_size: int = MAX_CHUNK_SIZE,
    overlap_size: int = CHUNK_OVERLAP_SIZE,
) -> list[TextChunk]:
    if target_size <= 0 or max_size <= 0 or overlap_size < 0:
        raise ValueError('Chunk sizes must be positive and overlap must be non-negative')
    if max_size < target_size:
        raise ValueError('max_size must be greater than or equal to target_size')
    if overlap_size >= max_size:
        raise ValueError('overlap_size must be smaller than max_size')

    chunks: list[TextChunk] = []
    current: list[_TextUnit] = []
    current_is_overlap = False
    for unit in _build_text_units(text, max_size):
        if current:
            crosses_section = unit.starts_section
            exceeds_max_size = unit.char_end - current[0].char_start > max_size
            if crosses_section:
                if not current_is_overlap:
                    chunks.append(_build_chunk(current, text))
                current = []
                current_is_overlap = False
            elif exceeds_max_size:
                if not current_is_overlap:
                    chunks.append(_build_chunk(current, text))
                    current = _trailing_units(current, overlap_size)
                    current_is_overlap = bool(current)
                else:
                    current = []
                    current_is_overlap = False
        current.append(unit)
        current_is_overlap = False
        if unit.char_end - current[0].char_start >= target_size:
            chunks.append(_build_chunk(current, text))
            current = _trailing_units(current, overlap_size)
            current_is_overlap = bool(current)

    if current and not current_is_overlap:
        chunks.append(_build_chunk(current, text))
    return chunks


def chunk_document(
    document: IngestedDocument,
    target_size: int = TARGET_CHUNK_SIZE,
    max_size: int = MAX_CHUNK_SIZE,
    overlap_size: int = CHUNK_OVERLAP_SIZE,
) -> list[DocumentChunk]:
    chunks = chunk_text(document.text, target_size, max_size, overlap_size)
    return [
        DocumentChunk(
            chunk_id=f'{document.document_id}_c{index + 1:04d}',
            document_id=document.document_id,
            source_id=document.source_id,
            source_url=document.source_url,
            final_url=document.final_url,
            publisher=document.publisher,
            page_title=document.page_title,
            captured_at=document.captured_at,
            chunk_index=index,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
            text=chunk.text,
            policy_area=document.policy_area,
            jurisdiction=document.jurisdiction,
            language=document.language,
            source_priority=document.source_priority,
            extraction_method=document.extraction_method,
            chunk_method=CHUNK_METHOD,
            chunk_schema_version=CHUNK_SCHEMA_VERSION,
        )
        for index, chunk in enumerate(chunks)
    ]
