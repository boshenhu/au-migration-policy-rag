from __future__ import annotations

import argparse
from pathlib import Path

from .golden import validate_golden_files

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCES_PATH = PROJECT_ROOT / "data" / "seed_sources.csv"
DEFAULT_SEED_PATH = PROJECT_ROOT / "eval" / "golden_questions.seed.jsonl"
DEFAULT_CANDIDATES_PATH = PROJECT_ROOT / "eval" / "golden_questions.candidates.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate golden question contracts")
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES_PATH)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED_PATH)
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES_PATH)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    errors = validate_golden_files(args.seed, args.candidates, args.sources)
    if errors:
        for error in errors:
            print(error)
        return 1

    print("Golden question contracts are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
