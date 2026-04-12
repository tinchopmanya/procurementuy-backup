from __future__ import annotations

import logging

from app.services.discovery import DiscoveryGovernanceService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    result = DiscoveryGovernanceService(db_session_manager).discover_resources()
    print(
        f"status={result.status} "
        f"datasets_seen={result.datasets_seen} "
        f"resources_seen={result.resources_seen} "
        f"resources_changed={result.resources_changed}"
    )


if __name__ == "__main__":
    main()
