from __future__ import annotations

import argparse

from procurement_db.session import db_session_manager
from worker.document_segments import ExtractDocumentSegmentService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Materialize structured segments from persisted document page text")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of documents to inspect")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = ExtractDocumentSegmentService(db_session_manager).run(limit=args.limit)
    print(
        f"ingestion_run_id={result.ingestion_run_id} "
        f"documents_seen={result.documents_seen} "
        f"documents_segmented={result.documents_segmented} "
        f"segments_written={result.segments_written}"
    )


if __name__ == "__main__":
    main()
