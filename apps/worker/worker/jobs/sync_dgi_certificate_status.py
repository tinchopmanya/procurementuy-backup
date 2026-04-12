from __future__ import annotations

import argparse
import logging

from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync DGI certificate status cache for suppliers")
    parser.add_argument("--tax-id", action="append", default=None, help="RUT/RUC a consultar")
    parser.add_argument("--limit", type=int, default=10, help="Maximo de proveedores a consultar")
    parser.add_argument("--force", action="store_true", help="Ignora cache reciente")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = ProcurementEnrichmentSyncService(db_session_manager).sync_dgi_certificate_status(
        tax_ids=args.tax_id,
        limit=args.limit,
        force=args.force,
    )
    print(f"source={result.source_code} status={result.status} seen={result.records_seen} written={result.records_written}")


if __name__ == "__main__":
    main()
