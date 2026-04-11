from __future__ import annotations

import argparse

from procurement_db.session import db_session_manager
from worker.structured_facts import ExtractStructuredFactsService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract deterministic structured facts from document page text")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of documents to inspect")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = ExtractStructuredFactsService(db_session_manager).run(limit=args.limit)
    print(
        f"extraction_run_id={result.extraction_run_id} "
        f"documents_seen={result.documents_seen} "
        f"facts_written={result.facts_written}"
    )


if __name__ == "__main__":
    main()
