from __future__ import annotations

import argparse
from datetime import date

from procurement_db.session import db_session_manager
from worker.arce_current_calls import IngestArceCurrentCallsService


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ingest ARCE current calls into PostgreSQL")
    parser.add_argument("--start-date", type=_parse_date, help="Start date in YYYY-MM-DD format")
    parser.add_argument("--end-date", type=_parse_date, help="End date in YYYY-MM-DD format")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = IngestArceCurrentCallsService(db_session_manager).run(start_date=args.start_date, end_date=args.end_date)
    print(
        f"ingestion_run_id={result.ingestion_run_id} "
        f"source_snapshot_id={result.source_snapshot_id} "
        f"records_seen={result.records_seen} "
        f"records_written={result.records_written} "
        f"content_sha256={result.content_sha256}"
    )


if __name__ == "__main__":
    main()
