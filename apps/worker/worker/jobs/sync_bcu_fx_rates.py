from __future__ import annotations

import logging

from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    result = ProcurementEnrichmentSyncService(db_session_manager).sync_bcu_fx_rates()
    print(f"source={result.source_code} status={result.status} seen={result.records_seen} written={result.records_written}")


if __name__ == "__main__":
    main()
