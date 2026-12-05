from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    source_name: str
    source_url: str
    source_type: str
    priority: str
    why_this_source: str
    local_path: str = ""


@dataclass(frozen=True)
class FetchResponse:
    final_url: str
    status_code: int
    content_type: str
    body: bytes


@dataclass(frozen=True)
class IngestedDocument:
    document_id: str
    source_id: str
    source_url: str
    final_url: str
    publisher: str
    page_title: str
    source_type: str
    jurisdiction: str
    policy_area: str
    language: str
    captured_at: str
    fetched_at: str
    last_verified_at: str
    http_status: int
    content_type: str
    source_sha256: str
    text_sha256: str
    extraction_method: str
    source_priority: str
    page_count: int = 1
    quality_flags: list[str] = field(default_factory=list)
    raw_html: str = ""
    text: str = ""

    def metadata(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("raw_html")
        data.pop("text")
        return data
