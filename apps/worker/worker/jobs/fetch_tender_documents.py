from __future__ import annotations

import argparse
import logging

from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings
from worker.tender_documents import FetchTenderDocumentsService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch tender documents for persisted ARCE tenders")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of tenders to inspect")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = FetchTenderDocumentsService(db_session_manager).run(limit=args.limit)
    print(
        f"ingestion_run_id={result.ingestion_run_id} "
        f"tenders_seen={result.tenders_seen} "
        f"documents_detected={result.documents_detected} "
        f"documents_written={result.documents_written}"
    )


if __name__ == "__main__":
    main()
