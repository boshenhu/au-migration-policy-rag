from __future__ import annotations

from pathlib import Path
from typing import Any

import pdfplumber

from .extractor import normalize_text


def extract_pdf(path: Path) -> tuple[str, str, int]:
    """Extract a page-preserving title and text from a local PDF."""
    with pdfplumber.open(path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
        title = _title_from_metadata(pdf.metadata)
        text = "\n\n\n".join(page.strip() for page in pages)
        return title, normalize_text(text), len(pages)


def _title_from_metadata(metadata: dict[str, Any] | None) -> str:
    value = (metadata or {}).get("Title")
    if isinstance(value, str) and value.strip():
        return normalize_text(value)
    return ""
