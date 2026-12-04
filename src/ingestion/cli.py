from __future__ import annotations

import argparse
from pathlib import Path

from .service import run_ingestion
from .sources import load_sources

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCES_PATH = PROJECT_ROOT / "data" / "seed_sources.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "ingestion"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest official Australian policy pages")
    parser.add_argument(
        "--sources",
        type=Path,
        default=DEFAULT_SOURCES_PATH,
        help="Path to the source CSV (default: data/seed_sources.csv)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for raw HTML, extracted text, and metadata (default: artifacts/ingestion)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Number of source rows to ingest when --source-ids is not set (default: 3)",
    )
    parser.add_argument(
        "--source-ids",
        default=None,
        help="Comma-separated source IDs to ingest; overrides --limit",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_ids = [value.strip() for value in args.source_ids.split(",")] if args.source_ids else None
    sources = load_sources(args.sources, limit=args.limit, source_ids=source_ids)
    documents = run_ingestion(sources, args.output_dir)

    print(f"Ingested {len(documents)} pages into {args.output_dir}")
    for document in documents:
        flags = ", ".join(document["quality_flags"]) or "none"
        print(f"- {document['document_id']}: {document['page_title']} ({flags})")


if __name__ == "__main__":
    main()