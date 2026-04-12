import argparse
import logging

from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync ARCE OCDS historical awards into supplier award history")
    parser.add_argument("--year", dest="years", action="append", type=int, help="Procesa un anio especifico; se puede repetir")
    parser.add_argument("--limit-files", type=int, default=None, help="Procesa solo los primeros N ZIPs seleccionados")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = ProcurementEnrichmentSyncService(db_session_manager).sync_arce_awards_history(
        years=args.years,
        limit_files=args.limit_files,
    )
    print(f"source={result.source_code} status={result.status} seen={result.records_seen} written={result.records_written}")


if __name__ == "__main__":
    main()
