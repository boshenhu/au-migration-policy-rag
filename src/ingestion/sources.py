from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from .models import SourceRecord


def load_sources(path: Path, limit: int | None = None, source_ids: Iterable[str] | None = None) -> list[SourceRecord]:
    """Load source records from the seed CSV.

    ``source_ids`` takes precedence over ``limit``. This keeps the CLI useful for both the
    three-page vertical slice and later full-corpus runs.
    """
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    records = [
        SourceRecord(
            source_id=row["source_id"],
            source_name=row["source_name"],
            source_url=row["source_url"],
            source_type=row["source_type"],
            priority=row["priority"],
            why_this_source=row["why_this_source"],
            local_path=row.get("local_path") or "",
        )
        for row in rows
    ]

    selected_ids = set(source_ids) if source_ids is not None else None
    selected = [record for record in records if selected_ids is None or record.source_id in selected_ids]
    if selected_ids is not None:
        missing = selected_ids - {record.source_id for record in records}
        if missing:
            raise ValueError(f"Unknown source IDs: {', '.join(sorted(missing))}")

    if limit is not None:
        selected = selected[:limit]

    return selected
