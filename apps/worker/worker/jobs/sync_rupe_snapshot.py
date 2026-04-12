import logging
import argparse

from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync RUPE snapshot into suppliers")
    parser.add_argument("--limit", type=int, default=None, help="Procesa solo las primeras N filas del snapshot")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = ProcurementEnrichmentSyncService(db_session_manager).sync_rupe_snapshot(limit=args.limit)
    print(f"source={result.source_code} status={result.status} seen={result.records_seen} written={result.records_written}")


if __name__ == "__main__":
    main()
