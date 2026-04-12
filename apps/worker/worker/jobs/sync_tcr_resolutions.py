from __future__ import annotations

import argparse
import logging

from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync TCR resolutions for procurement enrichment")
    parser.add_argument("--query", action="append", default=None, help="Consulta de busqueda en TCR")
    parser.add_argument("--limit-per-query", type=int, default=20, help="Maximo de resoluciones por consulta")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = ProcurementEnrichmentSyncService(db_session_manager).sync_tcr_resolutions(
        queries=args.query,
        limit_per_query=args.limit_per_query,
    )
    print(f"source={result.source_code} status={result.status} seen={result.records_seen} written={result.records_written}")


if __name__ == "__main__":
    main()
