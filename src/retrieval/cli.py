from __future__ import annotations

import argparse
import json
from pathlib import Path

from .bm25 import BM25Index
from .evaluate import evaluate_bm25, read_jsonl

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CHUNKS_PATH = PROJECT_ROOT / "artifacts" / "ingestion" / "chunks.jsonl"
DEFAULT_CANDIDATES_PATH = PROJECT_ROOT / "eval" / "golden_questions.candidates.jsonl"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "artifacts" / "retrieval" / "bm25-baseline.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search ingested chunks with BM25")
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS_PATH)
    parser.add_argument("--query", help="Run a single BM25 query")
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--top-k", type=int, default=5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.query:
        chunks = read_jsonl(args.chunks)
        index = BM25Index(chunks)
        for hit in index.search(args.query, top_k=args.top_k):
            record = {
                "rank": hit.rank,
                "score": round(hit.score, 6),
                "chunk_id": hit.chunk_id,
                "text": hit.text,
            }
            print(json.dumps(record, ensure_ascii=False, sort_keys=True))
        return

    rows = evaluate_bm25(args.chunks, args.candidates, args.output, top_k=args.top_k)
    hit_count = sum(1 for row in rows if row["hit"])
    print(f"BM25 top-{args.top_k}: {hit_count}/{len(rows)} evidence chunks retrieved")
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
